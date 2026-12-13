# Live 3D editor

A page on the user's computer shows the build in 3D with their textures. They look, select and edit;
you are told every change, and yours appear in the page at once. Nothing leaves the computer.
It needs a place where you can start a local server (Claude Code), not claude.ai.

## Start

```bash
# no-run
python "<skill dir>/scripts/mcbuild" live open build.litematic     # prints the address of the page
python "<skill dir>/scripts/mcbuild" live status                   # selection and changes of the user
python "<skill dir>/scripts/mcbuild" live wait                     # returns when the user writes in the page
python "<skill dir>/scripts/mcbuild" live save                     # write the schematic
python "<skill dir>/scripts/mcbuild" live stop                     # save and close
```

- Opening another file reuses the same page and address; unsaved work of the first is saved.
- Show the page in your browser pane if you have one, and give the address: the user's own browser
  is smoother than a small or covered pane.
- Start `live wait` in the background at once, so that the user can talk to you from the page (see "The chat").
- Give the controls below in a short table the first time.

## Controls

| Gesture | Effect |
|---|---|
| Drag, right-drag, wheel | Turn around, move sideways, zoom |
| W A S D (Z Q S D on a French keyboard) or arrows, Space, Shift | Fly, up, down |
| Click | Select one block (Select tool) |
| Right click | Extend the box of the **whole current selection** up to that block; click again to grow it |
| Ctrl+click | Add or remove one block |
| Drag an arrow of the selection | Move that side: shrink it, or take in more layers |
| "Only", "−" beside a block in the Selection panel | Keep only that block, or leave it out |
| P | Previous selection |
| "To change…" (N), "I like it" | Leave a note on the selected blocks |
| T, Escape | Write in the chat, back to the build |
| Double click, F, H | Go to a block, go to the selection, see everything |
| V, B, X, G | Tools: select, place, break, replace (keeps the orientation) |
| Right click with another tool, middle click | Place a block; pick the block under the pointer |
| R, Delete, Escape | Rotate, delete, clear the selection |
| E, 1 to 9 | Every block of the game; the hotbar |
| Slider on the left | Hide the layers above, to see and edit rooms |
| Ctrl+Z, Ctrl+Y, Ctrl+S | Undo, redo, save |

Blocks behave as in the game: stairs, logs and trapdoors turn with the view, fences and panes
connect, doors and beds come and go whole, slabs merge.

## Working together

1. **Begin every turn with `live status` while a session is open.** It gives the selection and each
   block the user changed since your last look, with coordinates, undo included.
   "Here", "this", "these" mean the selection. If nothing is selected and the request needs a
   place, ask them to select it.
2. **Their edits are decisions.** Do not undo, repaint or "fix" them unless asked. A pattern in them
   (always spruce, removing every flower) is a preference: apply it to the rest.
3. **Edit with the whole toolkit**, then push. Coordinates are those of the file, the same in the
   page and in `live status`.

```python
# no-run
from mcbuild import live, paint
s = live.connect()
b = s.build                                     # the build now, the user's changes included
cells = s.selection                             # [(x, y, z), ...]
for x, y, z in cells:
    if b.get(x, y, z) == "minecraft:stone_bricks":
        b.set(x, y, z, "white_wool")            # placeholder, then a real gradient
paint.weather(b, "white_wool", ["calcite", "white_concrete", "smooth_stone", "andesite"])
print(s.push("worn plaster on this wall"))      # {"seq": 12, "count": 84, "kept": []}
```

4. **One idea, one push**, with a short label: each push is one step in the list of changes, which
   the user can undo. For a big change, push it in stages they can follow.
5. `push` never overwrites cells the user changed while you were working: they come back in `kept`.
   Read `s.build` again and adapt.
6. **Select for the user** with `s.select(cells, "the beams I would darken")`: they light up in the page with
   your words, and the user adjusts them with the arrows, Ctrl+click or the list. Use it when they ask you to
   select something, and before a change whose limits are a matter of taste ("is this what you call the
   porch?"). `live status` then says what they added and removed, and `s.selection` is the result: work on
   that, not on your first list. Their view does not move; the page tells them that F goes there.
   Find the cells by what they are, not by a box:

```python
# no-run
posts = [p for p, state in s.build if "spruce_fence" in state and p[1] < 9]
s.select(posts, "the posts of the gallery")
```

7. **Notes of the user.** They select a place and write what should change there, or say they like it. `live status` prints the open ones with
   their cells, each time, until they are settled; `s.pins` gives them to a script. Do each change, then settle it with what you did, in
   a few words: `s.settle(3, "raised by two blocks")` or `live done 3 "raised by two blocks"`; the page shows it. Leave the places they
   like alone: when a push touches one, `push` returns its number in `liked`, so undo or tell them. Notes are kept with the build.
8. **Check your work** with `render(s.build, ...)` and `lint(s.build)` as usual: you do not see the
   page move. Do not click or select in the page yourself while the user is in it.

## The chat

A panel on the right of the page, which the user can hide. In Claude Code it shows the conversation of this
session: their messages and your answers, never your tools or thoughts. Nothing to do for that, `live open`
and `live status` connect it. It is read from the session's log on this computer and stays there.

What they write in the page reaches you through `live wait`:

1. Run `live wait` **in the background** after `live open`, with no time limit. The page says "Claude is listening".
2. It ends when a message arrives and prints it, with the cells selected when it was sent, then the usual status.
   You are woken up by the end of the command.
3. Do what is asked and **answer in the session as usual**: your text shows in the page. Begin with a few words that
   recall the request, because the session itself does not show messages written in the page.
   If the page is not connected to the session (`live open` says so), answer with `live say "..."`.
4. **Start `live wait` again** before you finish your turn. Without it the page says that you will read messages at
   the next turn; `live status` prints them then, none is lost.

- Messages from the page are the user's own words about the build. For anything beyond the build (publishing,
  deleting files, installing, sending), ask for a yes in the session itself.
- Keep answers short: the panel is narrow. What you did, what to look at, one question at most.
- "the live session is closed" means the user or you stopped it: do not start it again by yourself.

## Files

- **Save** (button, Ctrl+S or `live save`) writes to the shared folder, and copies into the game
  folder when `setup` knows one. The first version is kept in `backups/`; unsaved work is also
  copied there every few seconds (`<name> unsaved`), in case the computer stops.
- A file opened from anywhere else is never overwritten: the copy goes to the shared folder.
- A saved copy loses chest contents, sign texts and entities. `live open` and the page say so when
  the file has any: repeat it to the user before they save.

## Textures

The page uses the same textures as the renders (see [user-setup.md](user-setup.md)). With a client
`.jar`, it draws Minecraft's own block models; with the free pack, simplified shapes. Chests, heads
and banners are simplified in both.

## Versions

The bar shows the minimum version of the schematic ("Minecraft 26.4+"), highlighted when it is newer
than the version the user plays; hover it for the blocks responsible. Every recent block carries its
version in the list. `live status` says the same. Substitutes: [new-blocks.md](new-blocks.md).

## When something is wrong

- **The page does not answer:** `live status` says whether the session runs; `live open` starts it again. If
  the last session stopped without saving, it prints where the unsaved work is: offer to open that copy.
- **After updating the skill:** `live stop` then `live open`; the page loads its new version by itself.
- **Jerky movement:** the page is in a covered or tiny pane; open the address in a browser.
- **No 3D:** the browser lacks WebGL 2 or hardware acceleration is off.
