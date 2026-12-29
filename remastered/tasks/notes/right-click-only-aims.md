# Right mouse button only aims, hold E opens the action list (owner 2026-12-29) - small job, not built
Today: hold E (200 ms) opens the list; right mouse aims, but only with a gun in the hand. Empty hands, wire, knife, syringe: the right click still opens the list (rmb_aim.rs passes it on).
Change (AimRightMouse 1 / 2): the right click never opens the list. Gun = aim; knife = aim the throw once that is built (knife-throw/PLAN.md); anything else = nothing. List already open: right click
closes it (Cancel). The right clicks ctx_hold.rs posts itself, and the pad's tagged ones, still pass. AimRightMouse 0 = the game's own way, for those who switch aiming off.
Words: training tip "Context" loses "(or the right mouse button)"; loading tips and the options text too. Hold E with nothing in front = blend in (instinct plan): the list always goes first.
Test: with gun, wire, knife, empty hands; E held at a body, a door, an item; mouse button held while E is held; option off = as stock.
