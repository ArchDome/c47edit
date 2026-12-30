# Professional: 47 never reloads on his own

Owner, 2026-12-30: "On professional 47 never reloads on his own, you must hit r yourself."

- Professional only. Easy, Mom and Normal stay as they are.
- Both of the game's own requests are meant: the one after the shot that empties an automatic, and the one on the next pull of a dry pistol. A pull on a dry gun gives the dry click and nothing else.
- The reload key (keyboard, second key, controller button) always works. Two guns: the key reloads as now, nothing by itself.
- A reload that the player started goes on as now. Guards reload as before.
- Quick revive (second wind), taking a gun in hand, loading a save: none of them may reload the gun by a side door.
- The difficulty is read at the moment of the request (it can change with another campaign or a loaded save).
- Way in: hero slot 0x6dc in dual_reload.rs, which already tells the player's key from the game's own request, there only with two guns in hand.
