-- Debug warp: any screen from a cold boot. Scene list with flags: tools/debug/scenes.tsv; variables: docs/re/scenes.md.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='card_1'" --frames 900 --sheet
--   options, each --var NAME=1: GOD (no damage, lives and clock stay up)
--   scene_states.py regen also passes SCENE_FLAG/SCENE_VAL (the RAM byte proving the scene is reached): this logs
--   "SCENE_OK <scene>" / "SCENE_FAIL <scene>" each time that check flips, and ends the run once the scene has held for
--   its `hold` frames, so the state and shot are of the settled screen. Never reached = the run ends on SCENE_FAIL.
-- Nothing waits on a fixed frame number: every write hangs on the game reaching a known routine, so a rebuild that
-- shifts timing doesn't shift the warp. A scene is OK only when its flag holds, the game is inside the routine that
-- draws the scene (`on`), and the scene's own test (`want`) passes.

local function peek(a) return emu.read(a, emu.memType.snesMemory) end
local function poke(a, v) emu.write(a, v, emu.memType.snesMemory) end
local function poke16(a, v) poke(a, v & 0xFF); poke(a + 1, v >> 8) end

-- Which screen routine runs now: set when the game enters it. `since` = the frame it was entered.
local now, since = "boot", 0
for name, addr in pairs({ title = 0x82A0A4, card = 0x82B002, area = 0x82B0CB, password = 0x839008, option = 0x83958F,
                          stage = 0x818000, credits = 0x8288FF, bubble = 0x828AD1, finale = 0x82928D }) do
  L.on_exec(addr, addr, function()
    now, since = name, L.frame
    L.log("SCREEN " .. name .. " frame " .. L.frame)
  end)
end
local function age() return L.frame - since end

-- A press made by the scene: hold 6 frames, then release for `gap`.
local nextPress = 0
local function tap(button, gap)
  if L.frame >= nextPress then
    L.press(button, 6)
    nextPress = L.frame + 6 + (gap or 24)
  end
end
local function once(fn)
  local done
  return function(...) if not done then done = true; fn(...) end end
end

local titleUp = false  -- the title's own loop has started
local function mode() return emu.getState()["ppu.bgMode"] end

-- "GO!!" has gone and no stage result ($07CE counts one down) is running.
local function playing() return now == "stage" and age() > 350 and peek(0x7E07CE) == 0 end
local function time_up() poke(0x7E019C, 0); poke(0x7E019D, 0); poke(0x7E01C5, 0) end
local function die() poke(0x7E0800, peek(0x7E0525)) end  -- damage taken reaches the health maximum

-- Title choice, read from $019A at $80:958B
local PASSWORD, ENDLESS, VERSUS, OPTION, NEW_GAME = 0x81, 0x82, 0x83, 0x84, 0x80

-- Scene fields: on = routine that draws it; choice = title choice; step/loop = place in the story table; area = 2 Players
-- area; attract = let the title time out into the how-to (and demo = 0-2, the demo after it); each = run every frame inside `on`; want = extra test;
-- hold = frames it must hold before the shot (default 60).
local SCENES = {
  logo = { on = "boot", want = function() return L.frame > 60 end, hold = 40 },
  -- The logo spins in as Mode 7 (matrix $1800 = scale x cos, $1802 = scale x sin): shoot it almost upright.
  title_spin = { on = "title", hold = 1, want = function()
    return titleUp and mode() == 7 and peek(0x7E1801) == 1 and peek(0x7E1803) == 0 and peek(0x7E1802) < 0x40
  end },
  -- $1828 = 0 while the logo spins, 1 while the rest fades in, 2 once the menu takes input.
  title = { on = "title" },
  -- $17AE bit 5 picks the title's menu graphics; the 9th password flips it.
  title_other = { on = "title", other = true },
  title_newgame = { on = "title", menu = 1 },
  password = { choice = PASSWORD, on = "password", hold = 150 },
  password_wrong = { choice = PASSWORD, on = "password", hold = 30, each = function()
    if peek(0x7E1806) == 0 and age() > 120 then tap("start") end
  end, want = function() return peek(0x7E1806) > 0 end },
  -- The secret password of the second ending: red, yellow, blue, last slot never touched. It flips $17AE and shows a message.
  password_secret = { choice = PASSWORD, on = "password", hold = 30, each = function()
    if age() < 120 or peek(0x7E180B) ~= 0 then return end
    for slot, colour in ipairs({ 2, 0, 1 }) do poke(0x7E1801 + slot, colour) end
    tap("start")
  end, want = function() return peek(0x7E0090) >= 0x0C end },  -- its message has wiped in ($90 = step)
  option = { choice = OPTION, on = "option", hold = 120 },
  endless = { choice = ENDLESS, on = "stage", want = playing },
  howto = { attract = 0x19, on = "stage", want = function() return age() > 200 end },
  -- $018F = frames left of the demo; its last step (stage clear) is lit from about 160.
  howto_clear = { attract = 0x19, on = "stage", hold = 5, want = function()
    local left = peek(0x7E018F) | peek(0x7E0190) << 8
    return age() > 200 and left > 0 and left < 100
  end },
  credits = { step = 0x17, loop = 0, on = "credits" },
  bubble = { step = 0x17, loop = 0, on = "bubble", last_credit = true, hold = 150 },
  finale_girl = { step = 0x17, loop = 1, on = "finale", hold = 200 },
  finale_end = { step = 0x17, loop = 1, on = "finale", story = 6, hold = 260 },
}
for g = 1, 6 do SCENES["story_" .. g] = { step = 0x17, loop = 1, on = "finale", story = g, hold = 40 } end
for a = 0, 3 do
  local step = a * 6
  local function hint() return peek(0x7E180E) == 0 end  -- which page of the card is up
  local function reminder() return peek(0x7E180E) == 0xFF end
  SCENES["card_" .. a] = { step = step, on = "card", skip_pw = true, want = hint, hold = 150 }
  SCENES["card_pw_" .. a] = { step = step, on = "card", want = reminder, hold = 150 }
  SCENES["card2_pw_" .. a] = { step = step, loop = 1, on = "card", want = reminder, hold = 150 }
  SCENES["area_" .. a] = { choice = VERSUS, area = a, on = "area", hold = 150 }
  SCENES["versus_" .. a] = { choice = VERSUS, area = a, on = "stage", want = playing }
  for s = 1, 4 do SCENES[("stage_%d_%d"):format(a + 1, s)] = { step = step + s, on = "stage", want = playing, hold = 10 } end
end
for a = 0, 2 do
  SCENES["bonus_" .. a + 1] = { step = a * 6 + 5, on = "stage", want = playing }
  SCENES["demo_" .. a + 1] = { attract = 0x19, demo = a, on = "stage", want = playing }
end
local function from(base, extra)
  local t = {}
  for k, v in pairs(SCENES[base]) do t[k] = v end
  t.want, t.hold = nil, nil
  for k, v in pairs(extra) do t[k] = v end
  return t
end

-- Stage results: the game's own end checks read what these write, so each outcome plays its real sequence.
local function outcome(base, act) return from(base, { hold = 30, each = function() if playing() then act() end end }) end
SCENES.lose = outcome("stage_1_1", die)
SCENES.time_up = outcome("stage_1_1", time_up)
SCENES.endless_over = outcome("endless", die)
for a = 1, 4 do SCENES["clear_" .. a] = from(("stage_%d_1"):format(a), { clear = true, hold = 30 }) end
local function versus(p1, p2)  -- time runs out on these scores
  return outcome("versus_0", function() poke16(0x7E042A, p1); poke16(0x7E046A, p2); time_up() end)
end
SCENES.versus_win_1p = versus(0x0C00, 0x0400)
SCENES.versus_win_2p = versus(0x0400, 0x0C00)
SCENES.versus_draw = versus(0x0800, 0x0800)
-- The bonus stage ends once its fifth wave is out; its results wait a second or for a button, so hold that timer.
SCENES.bonus_results = from("bonus_1", { hold = 30, each = function()
  if playing() then
    poke(0x7E0641, 5)
    if peek(0x7E0647) == 0x0A then poke(0x7E064B, 0) end
  end
end })

-- Pause, by its button. Then the other effects of $82:B8F0, which runs entry $0171 (0-12) of the table at $82:B98C
-- when $02FD counts down to 0: 7 is the pause list (story stages), 6 a pause that only dims the screen (bonus and
-- versus stages), the rest are item effects without text.
local function pause(base)
  return from(base, { hold = 60, each = function()
    if playing() and peek(0x7E0171) == 0xFF then tap("start", 60) end
  end })
end
SCENES.pause, SCENES.pause_bonus, SCENES.pause_versus = pause("stage_1_1"), pause("bonus_1"), pause("versus_0")
for n = 0, 12 do
  if n ~= 6 and n ~= 7 then
    local start = once(function() poke(0x7E0171, n); poke(0x7E02FD, 1) end)
    SCENES["effect_" .. n] = from((n == 9 or n == 10) and "versus_0" or "stage_1_1", { hold = (n == 3 or n == 9 or n == 10) and 20 or 70, want = playing, each = function()
      if playing() then start() end
    end })
  end
end

local S
if SCENE and SCENE ~= "" then S = SCENES[SCENE] or error("warp.lua: no scene " .. tostring(SCENE)) end

if S then
  -- Title, once a frame: work its menu, leave it by Start, or let it time out into the attract mode.
  L.on_exec(0x82A17E, 0x82A17E, function()
    titleUp = true
    if S.attract then
      poke16(0x7E180E, 1)
    elseif S.on ~= "title" then
      tap("start", 40)
    else
      if S.menu and (peek(0x7E1828) < 2 or peek(0x7E184A) ~= S.menu) then tap("start", 40) end
      poke16(0x7E180E, 0x0280)
    end
  end)
  L.on_exec(0x80958B, 0x80958B, function()
    if S.attract then return end
    poke(0x7E019A, S.choice or NEW_GAME)
    if S.area then poke(0x7E17AC, S.area) end
    L.log("WARP " .. SCENE .. " frame " .. L.frame)
  end)
  if S.demo then
    -- The how-to runs first ($0134 = 19): cut its clock short, then pick the demo with the game's own counter.
    -- DEMO_CUT moves that frame: a demo replays buttons against a random stage, so it can end another way.
    L.on_frame(function()
      if now == "stage" and peek(0x7E0134) == 0x19 and age() > (DEMO_CUT or 60) then poke16(0x7E018F, 1) end
    end)
    L.on_exec(0x8095C2, 0x8095C2, function() poke(0x7E17A6, S.demo) end)
  end
  -- Story game: one step of the table at $80:96D2.
  L.on_exec(0x809637, 0x809637, once(function()
    if not S.step then return end
    poke(0x7E1785, S.step)
    poke(0x7E17AD, S.loop or 0)
    poke(0x7E01CA, S.skip_pw and 0xFF or 0)  -- 0 = the card shows the password reminder first
  end))
  -- Story stage, clear check: all four keys flown in, the player on a key panel and not in the air.
  if S.clear then
    L.on_exec(0x80BD70, 0x80BD70, function()
      if not playing() then return end
      for i = 0, 3 do poke(0x7E07F5 + i, 0xFF) end
      poke(0x7E082F, 1)
      poke(0x7E0602, 0)
    end)
  end
  if S.other then
    L.on_exec(0x82A0A4, 0x82A0A4, once(function() poke(0x7E17AE, peek(0x7E17AE) ~ 0x22) end))
  end
  -- Credits run a list of (time, step) at $82:91C3, place $1805: jump to its last four entries.
  if S.last_credit then L.on_exec(0x828AA5, 0x828AA5, once(function() poke16(0x7E1805, 0x70) end)) end
  -- Story text: $1814 = 4 x group + phase (0 set, 1 fade in, 2 hold, 3 fade out); start at the wanted group.
  -- A warp comes with clean memory, a played game with what the last stage left. Junk in the story's page buffer
  -- ($7F:E000) before the game fills it: rows it doesn't write then show (the playtest of phase 9 found such a band).
  if S.on == "finale" then
    L.on_exec(0x829401, 0x829401, once(function() for a = 0x7FE000, 0x7FEFFF do poke(a, 0x11) end end))
  end
  if S.story then L.on_exec(0x829826, 0x829826, once(function() poke(0x7E1814, 4 * (S.story - 1)) end)) end
end

local ok, held = nil, 0
L.on_frame(function(n)
  if GOD and now == "stage" and age() > 300 then
    for _, player in ipairs({ 0x7E0800, 0x7E0840 }) do
      poke(player, 0)         -- damage taken
      poke(player + 0x1B, 0)  -- damage still to be counted
    end
    poke(0x7E02FC, 5)         -- lives
    if peek(0x7E01C5) == 0 then poke(0x7E019D, 9) end  -- clock: never under 90
  end
  if S and now == "area" and S.on == "stage" and age() > 90 then tap("start") end
  if S and S.each and now == S.on then S.each() end
  if SCENE_FLAG then
    local hit = peek(SCENE_FLAG) == SCENE_VAL and (not S or now == S.on and (not S.want or S.want() == true))
    if hit ~= ok then
      L.log((hit and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      ok, held = hit, 0
    end
    held = held + 1
    if S and ok and held == (S.hold or 60) then
      L.dump_ppu("scene")     -- video memory for tools/debug/picture_check.py
      L.stop()
    end
  end
end)
