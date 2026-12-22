-- Cheat for turn-by-turn playtests (play.py --script tools/debug/playtest.lua --var GOD=1). play.py starts this script
-- anew on every step from a savestate, so unlike warp.lua it keeps no memory of which screen is up: every write hangs
-- on the stage engine's own clear check, which runs once a frame in a story stage only.
--   GOD=1     no damage, lives stay at 5, the clock never drops under 90
--   PIECES=n  every colour holds at least n pieces (4 make a key), so a stage takes fewer catches
-- Menus, cards, pause, clears and everything they show run as in the game. Variables: docs/re/scenes.md.

local function peek(a) return emu.read(a, emu.memType.snesMemory) end
local function poke(a, v) emu.write(a, v, emu.memType.snesMemory) end

L.on_exec(0x80BD70, 0x80BD70, function()
  if peek(0x7E07CE) ~= 0 then return end  -- a stage result is running
  if GOD then
    for _, player in ipairs({ 0x7E0800, 0x7E0840 }) do
      poke(player, 0)         -- damage taken
      poke(player + 0x1B, 0)  -- damage still to be counted
    end
    poke(0x7E02FC, 5)
    if peek(0x7E01C5) == 0 then poke(0x7E019D, 9) end
  end
  if PIECES then
    for a = 0x7E0640, 0x7E0643 do
      if peek(a) < PIECES then poke(a, PIECES) end
    end
  end
end)
