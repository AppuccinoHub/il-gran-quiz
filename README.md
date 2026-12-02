# Il Gran Quiz

Jeopardy-style review game for Italian Levels 1–4 and AP. Hosted on GitHub Pages. No accounts to create.

**Play here:** https://appuccinohub.github.io/il-gran-quiz/

**Student link (put this on the board or in Google Classroom):**  
https://appuccinohub.github.io/il-gran-quiz/play

Students type that page, then either enter the 5-letter class code or tap **Practice on my own**. On a live-room screen, the same address is shown in large type next to the code and QR. Use **Show students the link** on the teacher start page to project a full-screen card (big URL, QR, and a copy button).

A shorter custom domain (for example ilgranquiz.com) would need you to buy and connect it. Free subdomain services also need a new account. This `/play` address is the shortest option that uses only the existing GitHub Pages site, with no new sign-ups.

- `index.html` — teacher start page
- `play/` — student landing page (short link). The address works with or without a trailing slash.
- `teacher.html` — projected game. Students call out answers, the teacher clicks. The game checks answers, runs steals, keeps score. This mode is unchanged if you open it without `?live=1`.
- `student.html` — student version for solo play on a laptop, with a timer and a score code to turn in. Still works; students can also reach it from `/play`.
- `teacher.html?live=1` — live class play. A room code, the short student URL, and a QR appear on the teacher screen. Students join at `play` (or `join.html`).
- `join.html` — student join + buzz page (Chromebook, laptop, or phone). Still works with `?c=CODE`.
- `live-beta/` — an older unfinished Firebase experiment, not used.

Created by Assunta Scotto, December 1, 2026. © 2026 Assunta Scotto. All rights reserved.

## Live class play (how to run it)

1. On the projector computer, open the site and click **Teacher: start a live room**.
2. A 5-letter room code and a QR code appear while you set up teams. Leave this tab open.
3. Students on their Chromebook or laptop go to **appuccinohub.github.io/il-gran-quiz/play** (or scan the QR code) and type the 5-letter code.
4. Each student types a nickname (first name or a made-up name, not a last name) and picks a team.
5. On the setup screen, tap the level for this class (Level 1, 2, 3, 4, or AP). Leave **Spiral review** selected so the board is mostly that level, with a little review from earlier levels. Each clue has a small level badge (L1, L2, …). Then start the game and click tiles. When a clue is on the screen, students tap **BUZZ**. The first buzz is locked in, and later buzzes show in order. You click Correct or Not correct, same as always.
6. You can lock or reopen buzzers, and remove a student from the room. If someone refreshes, they rejoin with the same nickname.
7. For the bonus round, students can send a wager and an optional typed answer from their device; you still mark the points.
8. **Play Jeopardy music** (on the setup screen, the board header, and the clue screen) opens the Think! music in a new tab so the game keeps running. You can change the YouTube link in setup if the school blocks the default video.



## Hints and word banks

Every clue has a **Show hint** button and a **Show word bank** button. The hint is a short English help. The word bank mixes the answer with a few believable wrong options (the kind of mistakes students actually make). If a question in the bank did not already have a hint or options, the game fills them in.

By default a hint takes **25%** off the tile and a word bank takes **15%**. If a team uses both, the cuts add together (a 400-point clue would be worth 240). The cost is written on the button, on the “Worth … points” line, and on the score you award. You can change both percentages in setup (free, 15%, 25%, or 50%).

On Easy, the 100 and 200 tiles show the hint and word bank automatically, with no cut. On Standard, only the 100 tiles do. On Difficult, nothing is free — students type from 300 up, and help always costs the percentage you set.

In a live room, you can reveal the hint or word bank from the projector. Students see the same help on their devices, and the cut applies to the team that answers. A student can also tap **Ask for hint** or **Ask for word bank** on their device.

## Choosing a level and editing questions

1. Tap **Level 1**, **Level 2**, **Level 3**, **Level 4**, or **AP** at the top of the setup screen. The same choice is there for a live room, a projected game, and the solo student version.
2. Keep **Spiral review (new mix each game)** unless you want one of the original classic boards.
3. To add your own questions, or to approve or hide a drafted question, click **Edit level questions**. On a running game you may be asked for the Teacher PIN. Changes are saved in this browser. Use **Export questions** to keep a copy, and **Import questions** to load it on another computer.

Draft questions (marked Draft) stay off the board until you approve them.

If a student cannot connect, try refreshing their join page. Live play first uses PeerJS (browser-to-browser, plus a public TURN relay). If the school network blocks WebRTC, the game automatically falls back to an HTTPS relay (ntfy.sh, no signup). You do not need to set anything up. If both are blocked, keep going as a projected game: students call out answers and you click.

Up to 24 student devices can join. A typical class of about 10 is comfortable. Room codes last only while your teacher tab stays open.
