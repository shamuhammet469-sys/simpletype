# typemaster

Multiplayer typing races, monkeytype style. A mistake only marks that one word red, and you keep typing.

## Run it on Ubuntu

```bash
sudo apt install nodejs npm      # once
cd typemaster
npm install                      # once
npm start
```

Open http://localhost:3000, type your name and press enter. You get a room code.

## Easy address (no numbers)

```bash
sudo hostnamectl set-hostname typemaster   # once; your computer is now "typemaster"
sudo ufw allow 80                        # once, if the firewall is on
sudo PORT=80 node server.js
```
Friends on your Wi-Fi open **http://typemaster.local**. (If a phone can't open .local, use the IP address the terminal prints.)

## Let friends join

- **Same Wi-Fi:** the terminal prints a line like `friends on your wifi → http://192.168.1.5:3000`. Send them that link.
- **Friends anywhere (quick):** install cloudflared, then run this in a second terminal:
  `cloudflared tunnel --url http://localhost:3000`
  It prints a public `https://….trycloudflare.com` link. Send that to them. It works while your laptop is running.
- **Always online (free):** push this folder to GitHub, then create a free "Web Service" on render.com
  with build `npm install` and start `npm start`.

Click the room code in the top right to copy an invite link.

## How to play

- The host picks the word count (10/25/50/100) and punctuation, then presses **tab** or **start race**.
- There's a 3-second countdown, then everyone races the same words.
- Friends show up as coloured carets in your text (switch them on/off with **◎ cursors** in the top bar; everyone chooses for themselves), with progress bars above.
- Press **space** to jump to the next word, even if this one is wrong. A wrong word gets a red underline.
- Press **backspace** to fix a letter. You can only go back to the previous word if it has a mistake. Press **ctrl+backspace** to delete a whole word.
- wpm = correctly typed words (counted in characters ÷ 5) per minute. raw counts everything you typed.
