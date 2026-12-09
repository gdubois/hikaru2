# Glossary - Hikaru no Go 2 (GBA, JP) - English translation

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Seeded 2026-11-25 from `../hikaru/glossary.md` (game 1's v0.3 term table): names, terms and wording are
inherited from that patch (decisions.md #2). 31 of these strings were confirmed to decode in this dump
(`tools/romkin.py`); the rest are unverified here. A term that game 2's own script contradicts gets changed
here, with the contradiction noted.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: **dropped** (rule 7 reversed 2026-12-09, user - render `Hikaru`, never `Hikaru-kun`/`Hikaru-san`; the relationship rides on register and word choice, rule 12). Name order: **Western** (given first, `Hikaru Shindou`) per `tools/shared/TRANSLATION-RULES.md` 2 (decisions.md #20, supersedes #3/#4; shipped strings flip on next touch).
- Romanisation source: **game 1's v0.3 English script** - this game has no patch of its own (decisions.md #2).
- Credits / decorative kanji: **stay Japanese as shipped** (decisions.md #11 and #19).
- Register / flavour: follow v0.3 wording; it is the source of every term below that v0.3 already translated.
- Abbreviations: the length ladder of `tools/shared/TRANSLATION-RULES.md` 1 - full name, then first name only, then first-name letters + final period - rung recorded in the `max` column (decisions.md #20; redrawing the box stays the preferred fix).
- Full copy rules: `tools/shared/TRANSLATION-RULES.md` (binding; this file is the game's dictionary, rules 3).
## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?, <more>.
- <voice notes per character, or point to docs/style-reference.md>

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 佐為 | Sai | name table 6873E4: `Sai` (rung 2 - `Fujiwara no Sai` is 15 and blanks the plate, pass 84) | the ghost; 309 dialogue lines, the biggest voice in the game | "Sa-i", "Fujiwara" |
| ヒカル | Hikaru | name plates (table 6873E4): `Hikaru` - rules-1 rung 2, the plate composer blanks past 10 characters (pass 83) | title character; 進藤ヒカル = Hikaru Shindou (Western order, rules 2) | |
| あかり | Akari | - | 藤崎あかり - Akari Fujisaki; the honorific is dropped (rule 7), so just `Akari` | bare "Fujisaki" in menus (the name field holds the player name) |
| アキラ | Akira | name plates: `Akira` (rung 2 - `Akira Touya` is 11) | 塔矢アキラ - Akira Touya | |
| 進藤 | Shindou | - | Hikaru's family name; the title-screen brush kanji stays JP (decisions.md #8) | "Shindo", "Shindoh" |
| 塔矢 | Touya | - | Akira Touya; his father 塔矢行洋 is Kogyo Touya, the Meijin | "Toya" |
| 名人 | Meijin | - | title used as a name for Kogyo Touya | |
| 加賀 | Kaga | - | Kaga of the shogi club | |
| 筒井 | Tsutsui | - | go-club president; 筒井公宏 = Kimihiro Tsutsui | "Tsitsui" - one speaker tag in docs/re/hikago/hikago.xml has that typo, the ROM never does |
| 三谷 | Mitani | - | 三谷祐輝 = Yuuki Mitani | |
| 金子 | Kaneko | - | volleyball club | |
| 岸本 | Kishimoto | - | Touya's secretary; also the opponent name on record screens | |
| 平八 | Heihachi | - | 進藤平八 - Hikaru's father | |
| 市河 | Ishikawa | - | one dialogue line (docs/re/hikago/hikago.xml speaker tag) | |
| イノウエ | Inoue | - | one-off opponent of Heihachi, from Kutsuwa; the honorific is dropped (rule 7) | |
| 和谷義高 | Yoshitaka Waya | name plates: `Yoshitaka` (rung 2 - `Yoshitaka Waya` is 14) | insei; name table 6873E4, schedule rows 6D7B30/... | |
| 伊角慎一郎 | Shinichiro Sumikoro | rank rows: first name only (`Sumikoro`, rules-1 ladder rung 2 - the 72 px field cannot hold either full form) | insei, Morishita's pupil (table 6B7450); name table 6873E4, schedule 6D7B34/6D7B58 | |
| 福井雄太 | Yuta Fukui | - | boy insei (child voice, tables 6B2EB0/6BBD10); name table 6873E4 | |
| 奈瀬明日美 | Asami Nase | - | girl insei, aims at pro (tables 6B37F0/6BC440); name table 6873E4 | |
| 越智康介 | Kosuke Ochi | name plates: `Kosuke` (rung 2 - `Kosuke Ochi` is 11) | child pro (tables 6B4260/6B8320); name table 6873E4; 0x6D7B64 = "the Ochi home" | |
| 門脇龍彦 | Tatsuhiko Kadowaki | - | insei shihan (院生師範), ex student triple crown (table 6B53F0); name table 6873E4 | |
| 椿俊郎 | Toshiro Tsubaki | name plates: `Toshiro` (rung 2 - 15 chars blanks the plate, pass 84) | pool 0x687404 (batch 1), schedule row 6D7B4C | "Toshirou" |
| 森下 | Morishita | - | pro; 森下師匠 renders as just `Morishita` - the honorific is dropped (rule 7), the master relationship rides on register (0x6B7464/78); 森下家 = Morishita's (0x6D7B60) | |
| フク | Fuku | - | nickname in the schedule row 6D7B38 ("A plan with Fuku") - kept as heard | |
| 本田敏則 | Toshinori Honda | - | game-2-only: staff credit, label pool 0x687404 (0x687418) - romanised by the batch-3c controller ruling, which overrides credits-stay-JP (decisions.md #11); the field is unmeasured, see pass 21 | no ROM furigana - unverified |
| 冴木光二 | Koji Saeki | - | game-2-only: staff credit (0x68741C) | "Saeki Kouji" |
| 飯島良 | Ryo Iijima | - | game-2-only: staff credit (0x687420) | "Ryou" |
| 真柴充 | Mitsuru Makishiba | - | game-2-only: staff credit (0x687424) | 充 = "Mitsuru" unverified |
| 本田さん | Honda | - | game-2-only: a pro-exam finals candidate in the story streams (0x757CA4/0x757CBC) - the JP さん is dropped (rule 7); no furigana, reading unverified; distinct from the staff credit 本田敏則 above | "Honda" as a first name |
| 冴木 | Saeki | - | game-2-only: a 4-dan at the Ki-in in the study-group block (0x72A270 "おい、冴木。", 0x72A2C0 "彼は冴木四段" - male); same surname as the staff credit 冴木光二 above, which stays romanised | assuming the credit and the player are one person |
| しげ子 | Shigeko | - | game-2-only: Morishita's eldest daughter (0x72BA50 "森下家の長女のしげ子", 0x72BBDC, 0x72DCC8 しげ子ちゃん - the -chan is dropped, rule 7) | |
| 緒方 | Ogata | - | game-2-only: the 9-dan top pro (緒方九段) who lectures in the Go lectures and sets up the Festival challenge (streams 746290/7447C8); 緒方さん/緒方先生 render as just `Ogata` (honorifics dropped, rule 7) | no ROM furigana - unverified (the manga's 緒方精次 = Seiji Ogata) |
| 芦原弘幸 | Hiroyuki Ashihara | - | game-2-only: the 4-dan lecturer named in the Go-lecture corner (0x746360 「芦原弘幸四段」); a real pro's name, romanised as the manga prints it | no ROM furigana - unverified |
| 虎次郎 | Torajiro | - | game-2-only: Sai's first host, named in the farewell block (`0x724988` "私にその身を貸し与えた虎次郎", 140 years ago); the childhood name of the historical Honinbo Shusaku, whom Sai possessed | "Gocharo", "Kojuro" | no ROM furigana - the ordinary kun reading; mark verified against the g1 patch if 虎次郎 ever surfaces there |
| 洪秀英 | Suyong Hong | name plates: `Suyong` (rung 2 - 11 chars blanks the plate, pass 84) | game-2-only: the Korean insei in the name/label pool `0x687404` (slot `0x687408`), the sibling of 椿俊郎 above; VIZ's English edition prints exactly "Suyong Hong" (Vol. 9 blurb), and that is Western order (rules 2) over the ROM furigana ホン・スヨン (`0x74924C`). Pass 21 left it JP; pass 75 reversed that | "Hon Suyong" (the Japanese reading in Japanese order), "Hong Su-yeong" (the Korean romanisation - not what the licensed edition uses) |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| クツワ | Kutsuwa | - | town Heihachi beat Inoue in (0x31c5c3, 0x31c7ca) | |
| 海王中 | Kaio junior high | - | 海王 = Kaio; "打倒海王" = beat Kaio | "Kaiou" |
| 天元の間 | the Tengen room | - | the campaign parlour menu, table 75C618 - 天元 = tengen, the centre point; the 14-column field only fits "Go to Tengen" | |
| 記者室 | the press room | - | table 75C618 (the field fits only "Go to press") | |
| 大広間 | the great hall | - | table 75C618 ("Go to hall" in the 12-column field) | |
| ロビー | the lobby | - | table 75C618 | |
| 指導碁コーナー | the Go class | - | table 75C640; 指導碁 = a teaching game (v0.3 "teach at this classroom") | |
| 囲碁講座コーナー | the Go lectures | - | table 75C640 | |
| 葉瀬中 | Haze junior high | - | Hikaru's and ①'s school, named in the Ochi match intro (0x73FF60); game 1's v0.3 spells it "Haze" (Haze go club) | "Haze Junior High" capitalised mid-sentence |
| 囲碁フェスティバル | the Go Festival | - | the three-day event stream 73C808/754EC4 walks (day one is the 23rd); stalls = corner labels, 指導碁コーナー = the Go class | "Go Fest" |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 対局記録 | RECORDS | 64 px | drawn title of the archive screen (ROM 0x4FED74+0x4FEC74, two 32x16 blocks) | "KIFU" |
| 個別データ | DETAILS | 64 px | archive button, per-opponent stats (0x4FF7B4+0x4FF6B4) | "STATS" |
| 棋譜 | GAMES | 32 px | archive button, saved game-record list (0x4FF8CC) | "KIFU", "REPLAY" |
| 終了 | END | 32 px | archive button, leaves the archive (0x4FF9E4) - matches v0.3 text `End` | "EXIT", "QUIT" |
| 平仮名 | HIRA / GANA | 32 px | name-entry mode button, stacked two lines (label band y145-156) | "HIRAG.", "kana" |
| 片仮名 | KATA / KANA | 32 px | name-entry mode button, stacked two lines | "KATAK.", "kata" |
| 英数字 | A-Z / 0-9 | 32 px | name-entry mode button, stacked two lines - rephrased, "ALNUM" does not read at 5 px | "ALNUM", " alphanumeric" |
| 決定 | OK | 32 px | name-entry confirm button | "ENTER", "SELECT" |
| パス | PASS | 16 px | SELECT-bar tab (ROM 0x4F5C00) | "PS" |
| 終局 | END / GAME | 16 px | SELECT-bar tab, stacked (0x4F5B80) - v0.3 text says `End`, the drawn tab needs the noun | "ENDG", "OVER" |
| 投了 | GIVE / UP | 16 px | SELECT-bar tab, stacked (0x4F5B00) - v0.3 prose uses "resign", the tab reads plainer at 3 px caps | "RESIGN" (fits neither line), "QUIT" |
| 中断 | PA / USE | 16 px | SELECT-bar tab, stacked (0x4F5A80) - matches v0.3 `Pause` | "BRK", "SAVE" |
| 中断 (records card badge) | OPEN | 32 px | the red status badge on a free-play records/match card (`0xEDC5C0` HG02 pair, 32x16 OBJ tile `0x1B0`) marks a game that was interrupted and can be resumed (`中断データから再開します` = resume from the interrupt data) - Go-record idiom, fits the 32 px canvas | "QUIT" (reads as an action, not a status; conflicts with the tab ruling above), "ABANDONED"/"SUSPENDED" (no room) |
| 待った | UN / DO | 16 px | SELECT-bar tab, stacked (0x4F5A00) | "TAKE", "MULLIGAN" |
| 初手 | SET / UP | 16 px | SELECT-bar tab, stacked (0x4F5980) - free render of "first move"; the cell is inverted (white plate) | "1ST", "FIRST" |
| bar words (パス 終局 投了 中断 待った 初手) | PASS / END / RESIGN / PAUSE / UNDO / FIRST | 112 px | in-match SELECT-bar word strips, six 0x380 blocks at 0x4F5D4C+0x380k - one line, no stacking needed | "PS", "KIFU" |
| 名前変更 | RENAME | 96 px | options-screen label (BG atlas tiles, `docs/re/graphics.md` §Options labels) | "RENAME GAME" |
| バックアップ初期化 | ERASE DATA | 152 px | options-screen label, wipes the save - matches v0.3 text | "RESET", "DELETE SAVE" |
| 自動 | AUTO | 32 px | match-setup toggle, top row (0x4EB1EC) | "AUTOMATIC" |
| 設定 | SETUP | 32 px | match-setup top row (0x4EB0EC) and link-menu title half (0x4F30BC) | "SETTINGS" (41 px, fits nowhere here) |
| 演出 | FX | 32 px | match-setup ON/OFF toggle for presentation effects (0x4EAABC) - no v0.3 wording for it; one cell, the 30 px box cannot hold "EFFECTS" (41 px) | "EFFECTS", "EF-FECT", "SOUND" |
| 九路盤 | 9X9 / BOARD | 64 px | match-setup board size, two OBJ cells: the value 九 (0x4E6A74) then the fixed 路/盤 column (0x4E6634); v0.3 `9x9`, `board` | "9x9 BOARD" in one run |
| 黒番 | BLACK | 32 px | match-setup label by the stone ring (0x4E729C); v0.3 `Black` | "BLACK'S TURN" |
| 五目半 | 5.5 / KOMI | 32 px | match-setup komi - the big 五 is the digit five, so "5.5" (0x4EA474); the 16 px 目半 column takes "KOMI" in the 3 px set (0x4E9CF4); the other digits of the ring family read the same way - 3.5 / 4.5 / 6.5 / 7.5 (0x4E9FF4 / 0x4EA274 / 0x4E9DF4 / 0x4E9AF4) - and a negative komi is spelled by the 逆 cell next to it, see below; v0.3 `komi` | "5.5 KOMI" in 5x7 caps (27 px, will not fit), "POINTS" |
| 初心者設定 | BEGINNER / SETUP | 96 px | match-setup bottom row: BEGINNER is one run across 初心+心者 (0x4E96DC +0x300), SETUP its own cell (0x4E95DC); v0.3 `beginner` | "BEGIN/NER", "NEW USER", "BEG." |
| 置き石 | HANDICAP | 48 px | match-setup bottom row, handicap stones (0x4E9434 +0x180, one run stored right-to-left); v0.3 `handicap` | "STONE PLACEMENT" |
| 手合割 | HANDICAP | 64 px | the handicap pad's title 手合割設定 in the ring centre: `HANDICAP` over `SETUP` in the run 0x4EB8D4+0x200, both 16x16 定 copies (0x4EB854+0x80, 0x4EBAFC+0x80) blanked - ruling 25; v0.3 `handicap` | "HANDICAP SETTING" (94 px on one line), "HCAP" |
| 無 | NONE | 32 px | match-setup value cell, no handicap (0x4E9234); also the no-komi value cell 0x4EA694, where the pair with the コミ column reads "KOMI NONE", and the pads' no-stone tile 0x7F1820, where the kanji's stone disc is cleared away; v0.3 `None` | "NIL", "0" |
| 逆 | - (minus) | 16 px | komi sign cell 0x4E9A74: the ring reads "-3.5" / "-6.5" / "-7.5" across sign + digit + the KOMI column | "REV", "REVERSE", "NEG" |
| 子 (handicap tail) | STONES | 32 px | the ring's handicap tail: 置+子 painted as one run 0x4E8104+0x100 so the value reads "9 STONES"; the bottom-row word 置き石 is HANDICAP above | "STONE", "HCP" |
| 対局 | GAME | 32 px | match-setup button, starts the match (0x7EF0A0); v0.3 `game` | "MATCH", "PLAY" |
| 開始 | START | 64 px | match-setup button under 対局 (0x7EF1A0) | "BEGIN" |
| 通信設定 | LINK / SETUP | 64 px | link-cable menu title, two 32 px cells (0x4F31BC, 0x4F30BC) - v0.3 has no wording for the menu | "MULTIPLAYER" (77 px), "COMM." |
| 接続 | CONNECT | 64 px | link-cable menu button (0x4F32D4) | "LINK UP" |
| 自宅へ戻る | RETURN HOME | 80 px | link-cable menu button (0x4F36FC +0x280, one run right-to-left) | "BACK", "HOME" |
| 日本棋院 | Ki-in | - | schedule row 0x6D7B6C "To the Ki-in" (Japan Go Association) | "Nihon Ki-in" in engine lines (too long) |
| 碁会所 | Go parlor | - | schedule row 0x6D7B74 | "Go hall" |
| スケート場 | skating rink | - | scene card 0x9924D8 (pass 71); the outing block's rink visit | |
| 繁華街 | downtown | - | scene card 0x992C08; schedule row 0x6D7B70 "Trip to town" | "town" in prose |
| 学生三冠 | student triple crown | - | Kadowaki's title (0x6B53F4); 元学生三冠 = former champion | |
| 院生師範 | insei leader | - | Kadowaki's role, schedule row 0x6D7B80 | |
| 研究生 (Korea) | (Korean) insei | - | the Korean trainee's self-wording (0x6B6570/0x6B6590) | "trainee" |
| 青竜 / 白虎 / 朱雀 / 玄武 / 麒麟 | Seiryu / Byakko / Suzaku / Genbu / Kirin | 10 cols | the BG effect-line names, table 6F74C4 - romanised because "Blue Dragon" (11) and "Vermilion Bird" do not fit the 10-column field | "Blue Dragon", "Vermilion Bird", "Black Tortoise" |
| コウ | kou | - | game-1 tutorial notation kept throughout the problem-course and tutorial analysis (75D120-77FDE0, 7BECC4) | "ko" |
| 目 | moku | - | game-1 counts in moku; the problem results read "W wins by 7 moku." (774D34 family) - 減点 is penalty "points", not moku | "points" for 目 |
| 中手 | nakade | - | the placement that leaves one eye (7BECC4); ３目中手 = "3-moku nakade"; the JP itself glosses the reading (ナカデ) | "throw-in" |
| 欠け眼 | fake eye | - | game-1 v0.3 wording, reused in the 7BECC4 tutorial | "defective eye" |
| 打ち欠き | uchi-oki | - | the throw-in that makes the fake eye (0x7C1000); no game-1 wording exists | |
| サバキ | sabaki | - | 0x777BB0 - settling with light shape; no game-1 wording | |
| 味 | aji | - | 0x777BB4 (味が残っている = bad aji remains) | "taste" |
| 黒／白 (analysis lines) | Black / White | per-line budget | rule 22 (2026-12-09, pass-100): the player colors are proper nouns - a standalone go-colour B/W expands to Black/White wherever the rewrapped line still fits its JP-proxy budget; move labels (B1/W2), point labels (A-D), digit-adjacent 1W/2B and %-adjacent rank counters stay bare, and a budget-tight line keeps the bare form (style-guide) | bare `B`/`W` for a standalone colour ref that would fit, or `Black`/`White` on a move/point label or past the budget |
| 玄武 / 青竜 / 朱雀 / 白虎 / 麒麟 (pool) | Genbu / Seiryu / Suzaku / Byakko / Kirin | 4 JP cols, unmeasured | the same five in the label pool 0x6879A8-0x6879B8, beside the 石 versions - same romanisation as the BG effect names above | translated animal names |
| 雷神 / 風神 / 秀策 (stone labels) | Raijin / Fujin / Jussaku | 6 JP cols, unmeasured | stone pool 0x687B68-0x687B70 - 秀策 is Ku Jussaku (Honinbo Jusa), the historical player | "Jusa", "Jusaku", "Thunder God" |
| 石 labels (pool 0x687A98-0x687B74) | one word, 石 dropped | JP col, unmeasured | the stone pool lists each stone by effect/theme; every label carries 石 in JP, so EN is the bare word (炎石 Fire, 竹石 Bamboo, 鳴門石 Naruto); the JP's leading spaces are kept when the word still fits the JP field, trimmed when it does not | "Fire Stone", "X Stone" |
| 勝負手 / ツギ / 石取り / 最良 (pool 0x687998-0x6879A4) | Gamble / Join / Seize / Best | 4 JP cols, unmeasured | course-mode problem labels - ツギ = tsugi (the connection), 石取り the capture mini-game; short words chosen for the unmeasured field | "Connect", "Capture", "Best move" |
| 指導碁 | teaching game | 26-cell bubble | the story-word form of the 指導碁コーナー glossary row above ("Go class" is the place label only); 指導してくれる棋士 = the pro teaching here | "instruction game", "coaching game" |
| 調整手合い | tune-up game | 26-cell bubble | a game played to keep form during the pro-exam finals (0x7560A8); 武者修行 in the same block = training trip | "practice game" (that is the mode label 研修手合い) |
| 持碁 | tie (draw) | 26-cell box | the who-wins quiz's third answer (`同じ(持碁)` 0x7AAD60) - the shipped lesson-quiz wording reused, not a new one | "draw" on its own |
| コウダテ | kou-date | 22-cell lesson box | the ko threat (0x7B0EC8); the lesson glosses it as making the rival answer | bare "ko threat" - the lesson teaches the term |
| 研修日 | insei practice day | 26-cell bubble | the insei's weekly practice day (0x7449A0/0x745304); not the mode label 研修手合い = practice game | "training day" |
| 地 (technique narration) | ground / territory / land | per surface | the lesson/problem-course boxes say `ground`, as shipped (0x7BEEC0, 0x7C0620, 0x77E2C0); the shipped quiz feedback lines keep `territory` ("This becomes B territory."); match feedback uses `land` ("shrank White land") - each surface keeps its own wording | forcing one wording on every surface; a blanket territory->land swap |
| ゲタ (lesson 2-4) | net | 10-cell title / 22-cell lesson box | game 1's shipped lesson term (g1 "4-2.Net", "capture this stone with net") - the in-stream title `2-4↓Net` and the body rows follow it; the plan-table label `2-4. Net` (0x750B80) already shipped | "geta" in English copy (the JP katakana is the Go term for the net) |
| 外来 | outsider | 26-cell story bubble | pro-exam wording: a candidate who is not an insei (`0x71264C` "院生以外の受験生を、外来っていうんだよ") | "foreigner" |
| 中押し勝ち (result line) | `B +Res` / `W +Res` | 2 + 4 cells | the match-result line is TWO fragments - the colour word (0x017020/0x017058/0x0170AC `黒`) then the win word (0x01705C `中押し勝ち`); game 1's `%s +Res` (0x67b94) wording, the space carried by the colour fragment | "wins by resignation" (no room), `Res` alone |
| 黒 / 白 (result-line fragment) | `B ` / `W ` - with the trailing space | 2 cols | the composed result line copies the first fragment in halfwords: a 1-byte fragment swallows the fragment after it (measured on `freeplay_resign.txt` f7800) and a fragment placed at an odd ROM offset is dropped - the space is layout, not decoration | bare `B` / `W` in that fragment |
| 時間切れ負け | Time loss | 12 cols | the time-out result word (0x017028); game 1 has no time-out row to copy | "on time", "timeout" |
| 勝ち / 目 / 半目 / 目半 (result fragments) | ` win` / `pt` / `.5` / `.5` | 4 / 2 / 4 / 4 cols | the point-margin line is colour + margin + 勝ち in that order: `B  1 pt win`, `B .5 win`; game 1 writes the same result as ONE string (`%s +%d`, `%s +0.5` - 0x67bf8/0x67c04) but game 2 composes three fragments, so the win word has to be one of them | `%s +%d` verbatim (there is no `%s` to carry it) |
| 持碁 / 引き分け (result line) | Draw | 4 / 8 cols | game 1's result-word wording (0x67374 `持碁` -> `Draw`); the lesson-quiz answer box above keeps `tie (draw)` - the two surfaces keep their own wording | "tie" on the result line |

## Decisions from earlier batches
- 2026-11-21 archive screen: the four buttons + screen title above (chosen to fit the fixed 32/64 px art slots at the engine's 5-px font; "RECORDS" at scale 2 would be 82 px, so the title stays scale 1).
- 2026-11-22 name-entry mode buttons: full words, stacked over two lines at the 5x7 caps
  (button boxes measure 32x16 px, so one line holds 5 letters); 英数字 rephrased to
  A-Z / 0-9 rather than abbreviated.
- 2026-11-22 in-match SELECT-bar tabs: full words stacked over two lines in 3 px caps at
  pitch 4 (the cells are 16 px, so 4 letters per line); no abbreviations (decisions.md #10).
- 2026-11-23 in-match SELECT-bar words: the big word under the tabs is a separate baked
  strip per action, 112 px wide, so it takes the whole word in 5x7 capitals (no stacked
  abbreviations); words follow v0.3 prose (`pass`, `resign`, `End`, `Pause`) and the tab
  glossary above (`UNDO`, `FIRST`).
- 2026-11-23 match-setup / link-menu labels (pass 23): the baked OBJ cells are 16-80 px
  wide. A word is never broken mid-word: it takes one cell, or a contiguous run of cells
  (九路盤 -> 9X9 + BOARD at the JP's own break, 初心者 -> BEGINNER across the 初心/心者
  run beside SETUP), or the 3 px set at pitch 4 when the cell is only 16 px wide
  (目半 -> KOMI, the same fit the SELECT-bar tabs use). 演出 -> FX and 通信設定 -> LINK
  SETUP because v0.3 has no wording for them and "EFFECTS" / "MULTIPLAYER" measure past
  the cell (see `docs/re/multiplayer.md`, "Painted (pass 23)"). No glossary row for
  OFF/ON (Latin already) or the 「Rank」 plate letters (shared illustration tileset,
  left unpainted).
- 2026-11-25 story block (pass 18): campaign wording fixed as used - 院生試験 insei exam, 院生練習
  insei practice, １組/２組 group 1 / group 2, 予選 qualifier, 本戦 finals, 三冠 triple crown,
  学生名人 student Meijin, 学生本因坊 student Honinbo, 学生十傑 student Top Ten, アゲハマ prisoners,
  呼吸点 liberties (a stone's 交点 = intersections), 石のタテとヨコ a stone's sides, 着手禁止点
  illegal play (game-1's term), 小目 komoku, 上手 uwate (the stronger player, who takes white),
  石を打つ to play a stone. Lesson labels (10 cells a line, so titles not sentences): 囲碁とは What
  is Go (1-1), 囲めば取れる Surround (1-2), 石のタテとヨコ The sides of a stone (1-3). ①②
  (`0x8740`/`0x8741`) are name tokens drawn as the player's name - keep them byte-identical.
  ありがとうございます stays "Thank you for the game." (16 batch-1/2a rows already say it; g1's
  "Thank you very much." would split one phrase two ways), while お願いします takes g1's
  "Let's begin."
- 2026-11-25 label pool (pass 21): pool 0x687404 closed as translated-or-kept-JP. The digit
  and counter rows (０-９ and ' ０'-'１０', 〇 and 一-千) stay JP - alignment/metrics
  tokens, not UI copy; the ruling is per row-group in `docs/passes/` pass 21. 洪秀英
  (0x687408) is the one row pass 21 kept that pass 75 reversed: `Suyong Hong` (VIZ spelling).
  男の子/女の子 = BOY/GIRL and くん/さん = " kun"/" san" were already shipped in batch 1, so
  those rulings needed no new rows. Staff credits are romanised (controller override of
  decisions.md #11 for this pool only).
- 2026-11-25 batch 3d (pass 22): streams 73C808 / 754EC4 / 71C678 - the Nase birthday +
  Makishiba teaching-game block, the Ki-in / shopping outing block and the pro-exam finals
  calendar. Wording fixed as used: 本戦 = the finals, 予選 = the qualifier (pass 18),
  総当りのリーグ戦 = round-robin league, １３路盤 = 13x13 board, 手番 = colour, 全勝 =
  unbeaten / win them all, 合格点 = pass mark (problem-course tutor), 半目 = half a moku
  (glossary 目 = moku). 「５」/「碁」 wordplay kept as a gloss ("Aren't you punning on
  'Go' and 'five'?") - it is the only pun in the three streams.
- 2026-11-25 batch 3e (pass 24): streams 7258A0 / 729BA0 (the Ki-in study-group audition and
  the Morishita-house block) plus the lesson screens 7B24C4 / 7C6284 / 7CDE94 / 7D46B4
  (lessons 2-1, 3-2, 3-4, 3-6). Wording fixed as used: 研究会 = study group (already shipped
  from batch 3c), 師匠 = Master as Waya says it, ダメ = dame (pass 20), 通い弟子 = a pupil
  (no live-in claim on the JP). 冴木 = Saeki is a story player, not the staff credit (see the
  character row). Lesson screens: the stock lines keep the wording already shipped on that
  screen (0x7A6AB4/0x7A8AA4), not the problem-course form of the same JP - "You can't play
  there.", "Would you like to try↓again?", "Now let's practice.", "Cheese . . .". In-stream
  lesson titles are the JP's own words, not the menu labels in the 0x750B50 table: 2-1 / 3-2 /
  3-4 happen to agree ("Atari", "Moving↓Stones", "Making↓Territory"), but 終局について is
  3-6↓The End there while the menu label is 3-6.↓Ending the↓Game - the in-stream title box is
  two rows in the JP, so the three-word label does not fit.
- 2026-11-26 batch 3f (pass 25): streams 746290 / 7447C8 (the Go-lecture corner and the
  Festival-challenge block) plus the lesson screens 7AAD40 / 7B03A4 / 7B5A44 / 7B81A4 /
  7BC694 / 7BEC80 / 7C0A10 / 7C3384 / 7CA994 / 7D0FB4 (lessons 1-4, 1-6, 2-2, 2-3, 2-5, 2-6,
  3-1, 3-3, 3-5) and the eighteen 1-24..2-30 problem-course briefings. In-stream titles stay
  the JP's own words at 10 cells and the JP's row count, with the ASCII id the shipped 2-1 /
  2-6 titles use: 1-4↓Winning↓and Losing, 1-6↓Kou / Seki (the JP writes the nakaguro, ・),
  2-2↓Ladder, 2-3↓Snapback↓(Trap) (ウッテガエシ + its （追い落とし） gloss), 2-5↓Living↓Technique,
  2-6↓Life↓Capture (the shipped 0x7BEC18 wording), 3-1↓Opening↓(Joseki) (the JP's third row is
  （定石）), 3-3↓Middlegame, 3-5↓Endgame. Lesson stock lines again take the shipped screen
  wording verbatim ("Quite right.", "Quite so.", "You can't play there.", "To sum up.",
  "Incorrect.", "Correct.", "Captured 1W stone."-family, "Tie (draw)"). 绪方/Ogata and
  Ashihara are new names (see the character rows): Ogata is blunt and teases with くっくっくっ
  -> "Kukuku", matching the shipped 0x71C944 rendering, and ふふふ -> "Fufufu".
