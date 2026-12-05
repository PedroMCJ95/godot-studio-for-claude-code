# Checklist for a tester (Windows, Steam Deck, ROG Ally or another PC)

It is delivered together with the build when the studio cannot run that platform. The tester returns it filled in; until
then the platform stays "exported, untested". Written for someone outside the studio: short sentences, no jargon.

## Header (mandatory: without it the result cannot be attributed to a build)
- Main menu footer, copied as is (version · build · code in parentheses):
- Machine: CPU, GPU, RAM, system and version; resolution and Windows scale (100/125/150 %):
- Power mode (laptop or handheld: "low power", "balanced", "performance"):
- Controller used (Xbox, PlayStation, the console's own) or keyboard and mouse:

## Tests (mark OK / FAIL and, if it fails, what you saw)
1. It starts with a double click; Windows SmartScreen or the antivirus say something (copy the text):
2. Options → window mode: does it open windowed after restarting? Fullscreen: does it fill the whole screen with no borders?
3. In fullscreen, minimize (Windows+D or Alt+Tab) and come back: does it restore and keep responding?
4. With Windows scale at 125 % and 150 %: is any text cut off or off-screen?
5. New game: it enters without a black screen of more than 3 s.
6. Play 20 min without touching settings: fps in Options or with Steam's/the console's counter at the start and at the end.
7. With an advanced save (or yours): "Continue" loads and the game responds.
8. The whole menu and a purchase in the tree with the gamepad only: is there anything you cannot reach?
9. Quit from the menu: the process closes (Task Manager) and no error window appears.
10. (Deck/Ally) 1280×800 or 1920×1080 on a small screen: can everything be read without moving closer?

## If something fails
- Copy the log: `%APPDATA%\Godot\app_userdata\<game name>\logs\godot.log` on Windows
  (`~/.local/share/godot/app_userdata/<game name>/logs/godot.log` on Linux/Deck, path unconfirmed; the name is the project's). The studio writes the already resolved path in the zip's `README.txt`.
- A photo or short video of the moment and what you were doing in the 30 s before.

## When the list comes back (studio)
Each FAIL goes to the quality log with its owner (window and performance ⇒ `godot-engineer`; texts ⇒
`pc-ui-designer`; export, icon, signing ⇒ release) and the platform becomes "tested on <machine>, build <N>" only for
that build.
