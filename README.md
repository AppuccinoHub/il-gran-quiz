# Il Gran Quiz

Jeopardy-style review game for Italian 1 and 2. Hosted on GitHub Pages. No accounts to create.

**Play here:** https://appuccinohub.github.io/il-gran-quiz/

- `index.html` — start page
- `teacher.html` — projected game. Students call out answers, the teacher clicks. The game checks answers, runs steals, keeps score. This mode is unchanged if you open it without `?live=1`.
- `student.html` — student version for solo play on a laptop, with a timer and a score code to turn in.
- `teacher.html?live=1` — live class play. A room code and QR appear on the teacher screen. Students join at `join.html`.
- `join.html` — student join + buzz page (Chromebook or phone).
- `live-beta/` — an older unfinished Firebase experiment, not used.

Created by Assunta Scotto, December 1, 2026. © 2026 Assunta Scotto. All rights reserved.

## Live class play (how to run it)

1. On the projector computer, open the site and click **Teacher: start a live room**.
2. A 5-letter room code and a QR code appear while you set up teams. Leave this tab open.
3. Students on their Chromebook or phone scan the QR code, or go to the join page and type the code.
4. Each student types a nickname (first name or a made-up name, not a last name) and picks a team.
5. You start the game as usual and click tiles. When a clue is on the screen, students tap **BUZZ**. The first buzz is locked in, and later buzzes show in order. You click Correct or Not correct, same as always.
6. You can lock or reopen buzzers, and remove a student from the room. If someone refreshes, they rejoin with the same nickname.
7. For the bonus round, students can send a wager and an optional typed answer from their device; you still mark the points.

If a student cannot connect, try refreshing their join page. Live play first uses PeerJS (browser-to-browser, plus a public TURN relay). If the school network blocks WebRTC, the game automatically falls back to an HTTPS relay (ntfy.sh, no signup). You do not need to set anything up. If both are blocked, keep going as a projected game: students call out answers and you click.

Up to 24 student devices can join. A typical class of about 10 is comfortable. Room codes last only while your teacher tab stays open.
