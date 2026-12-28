> Reader's notes on one slice of the script, for translators and reviewers. **`glossary.md` and `docs/translator-brief.md` win** wherever these notes propose something else.

# Slice x: side scripts

How reachability was judged: I searched every script's resource-name pool for the script's name, and read the state
dispatcher in the EXE (0x80013E40). This is static reading; nothing was run in the emulator. "Called by" means the name is in
that scene's pool.

## 1. Scripts

| Script | What it is | Reachable? |
|---|---|---|
| ABEL | hidden Movie Mode; a random or chosen cast member introduces "all movies" | **Yes, by a cheat.** The title routine jumps to it after a five-step pad sequence |
| HEISI | soldiers shouting off-screen while Tatsuta runs loose in Tiger Gate | Yes: C500, C520, C550, C580, C590 |
| HEISI2 | the hiding soldier found by the pet Reilulu | Yes: C250, C380 |
| HEISI3 | the same soldier found by Kasumi's party | Yes: C250, C380 |
| II | Sui's party keeps finding the missionary Ii; bargain for the Umber Dagger | Yes: C100, C110, C250, C260 |
| II2 | the same with Tatsuta along; Ii gives the Violet Dagger | Yes: the four above plus C450, C460, C470 |
| KASUMI | Lilean wakes alive; Kasumi, Ai and Will arrive in the future | Yes: C380, C490, C720, C740, C780, C820 |
| TREDIAN | the merchant's three-choice quiz; wins the Torch | Yes: A010, A020, A030, A050, A060 |
| SELECT | "prologue finished / restart / resume" chapter list | **Debug only**: no script or EXE string names it. The real select is a menu |
| START | developer start menu (movie mode, three eras, "alpha version notes") | **Debug only**: EXE state 19, which only returns itself; otherwise named only by TEST |
| TEST | loose copies of lines and pictures from all eras | **Debug only**: same dead state |

Translate SELECT, START and TEST last and briefly. TEST's lines are near copies of story lines (for instance TEST_0007 =
A-scene Will and Ales; TEST_0033 = C210_0192), so reuse the story translation. TEST_0010 はいつぎ。("Okay, next.") and
TEST_0024 うぃ。("Yup.") are developer notes.

### ABEL: the cheat
Argerich gives it away in ABEL_0027: アーベルやから、ＡＢＥＬ＋ＳＴＡＲＴボタンやで. The table at 0x80065CF8 holds pad
values 0x20, 0x40, 0x08, 0x04, 0x800. With the usual PS1 bit order that is Circle, Cross, R1, L1, Start (inference; try it in the
emulator). The buttons do not depend on the text, so English keeps "ABEL + START". Abel is the developer.
Each entry is one speaker's greeting; keep every voice in character, as this is a cast reunion. ABEL_0034-0036 are
only Reilulu's squeaks. The other scripts that share lines with ABEL do so only for these (C-scenes reuse the squeaks).

### HEISI, in story context
Tatsuta (the "brat") acts as a decoy inside Tiger Gate. The shouts are also hints: two crests open the gate, the Tiger
Crest (`\i31`) has been moved, the barrier needs a remote or the record room, the upper floor is open. HEISI_0004-0007 are
**one sentence built from pieces**: 「なんでも、」+「ラーライ‥‥何とかなど」/「テテだか、チチだか」+「叫んでいるらしいぞ！」. Whatever order the
pieces are shown in, English must still read well; suggestion: "They say he's yelling" + "about some 'Lalai-something'" /
"about a Tete or a Chichi" + "at the top of his lungs!" Check the order in the emulator.

### HEISI2 / HEISI3
A soldier was told by Zazan to hide with the Tiger Crest. Reilulu (he takes it for an extinct "Ferrex") keeps finding him, so he
moves on, dropping hints about the next place: "where you can see the sea and the temple" and the cathedral. In HEISI3 the humans find him,
and one of them looks just like Lilean, whom Zazan is said to have cut down. It *is* Lilean, who is travelling with
Kasumi (KASUMI_0001-0004). He talks himself out of it as a ghost. Payoff in C120_0143-0145 (c1): he hands her the crest.

### II / II2
Ii appears in random places and gets more fed up at each meeting; the lines are picked by meeting count, up to 50 and 100.
- **II**: four joke choices (II_0070-0073) and the real one (II_0074, food and dagger). Every wrong one makes Ii flee or changes nothing.
  The real one costs **all food** and returns the **Umber Dagger** (`\i34`). Ii explains that the royal daggers lead to the Door of
  Knowledge, opened by the **Key of Will** (`\i30`) that only the royal heir can hold, and behind it a "holy item that destroys the devil".
- **II2**: Ii bolts at the sight of Tatsuta. Without him, Sui must hold something tied to the four elements; then Ii gives the
  **Violet Dagger** (`\i36`) and an oracle: Zazan locked High Priest Uu in a prison guarded by a forest.
- "A certain item" in II2_0071 must stay vague: it is a hint, not an answer.

### KASUMI
Lilean, struck down by Zazan, thinks she is dead, then wakes. KASUMI_0002/0003 are an unnamed 声: do not name Kasumi before
0004. Kasumi asks if this is "the Promised Land", linking eras B and C.

### TREDIAN
Tredian will sell the **Torch** (`\i16`) only to someone with "business sense", proved by three quiz questions. Wrong answers send
Ales off to find her again somewhere in Ul. After 100 meetings she gives it away (TREDIAN_0050). Counters: `\$5` correct answers, `\$6`
meetings, `\$7` misses on this question, `\$8` question number, `\$9` total misses. Write them so that 1 also reads well ("Question No. \$8",
"times met: \$6"). TREDIAN_0057-0059 join into one speech; 0059 starts with 「。」 only to close the sentence, so end 0058 without a full stop or
let 0059 open with "...".

## 2. Characters

- **Tredian** (トレディアン): female merchant (女だてらに, a1). あたしゃ / 私, あんた, ～だねぇ; teases Ales ("I could eat you up"). Voice: brassy
  market woman, friendly, flirty. Name probably from "trade" (inference).
- **Ii** (イー): male missionary; tagged 男 at first meeting, and jokes himself that he "talks like an okama" (c1). ～でごじゃる mixed
  with ～わン, ～よン; 私 / あたし / アタチ. His mouse is **Mikey** (マイキー). Voice: camp, sing-song, drawn-out final sounds ("Hellooo~"), mock-courtly
  "forsooth" for ごじゃる. No slurs: he is a comic but clever character.
- **Hiding soldier** (兵士): male, grumbling, admires Lilean. オレ, formal どの for Lilean. Voice: a bored guard talking to himself.
- **Soldiers** (兵士の声): barking officers and "Yes, sir!".
- **Lilean** (リリーヌ): female knight, long-eared; ウフフーン, ～のよっ, and as captain ～だよ. Devoted to Zazan ("your faithful servant").
  Voice: sultry and commanding; hollow and lost in KASUMI.
- **Titi** (ティティ): young female scholar with a Hakata-like dialect (～ばい, ～とです, ～けん). Voice: earnest, bookish, with a light
  regional flavour; do not tie it to one real place.
- **Lalaila** (ラーライラ, called ライリー by Sui): Sui's attendant, stiff and polite with sudden violence. Deadpan.
- **Tatsuta** (タツタ): boy, オイラ, cocky; brother of Lily. Voice: street kid.
- **Lili** (リリィ): Tatsuta's little sister; eerie giggles. Spelling is a proposal, kept apart from Lilean.
- **Zazan** (ザザン): speaks in broken pieces, every word split by commas (ABEL_0004). Keep the halting rhythm: "You. Shall. Watch. The
  movie."
- **Reilulu** (レイルル): the pet, a ferret-like フェレックス ("Ferrex"). Only squeaks.
- **Nene**, **Uu** ("the mambo-loving Uu"), **Ina** (イイナ), **Watts**, **Horini**, **Costner** (security guard, ～なのだ), **Bellmer** (ベルマー, thug),
  **Bunan** (ブナン, フン！ at every line): one greeting each in ABEL.
- **Argerich** (アルゲリーチ): Kansai dialect. **Reina**: English mixed into Japanese (アメイジン・サプライズ): in English, give her another marker, such
  as bubbly showbiz phrases.

## 3. Twists and disguises

- HEISI3_0002/0003, HEISI2_0004: soldiers believe Lilean is dead. The "resemblance" must look like a joke first.
- KASUMI_0001 and HEISI2_0004: Zazan is said to have cut her down, yet she lives; do not explain why.
- II2_0061 "（まさか、ねぇ‥‥。）": Sui suspects something about Ii and Tatsuta. Keep it open: "(No... it couldn't be...)".
- II_0088: the "devil that destroyed the old world" is, per c3, the same being as the past era's god. Use "the devil", never "Mother Heart".
- ABEL_0004 and ABEL_0012: Zazan and Ales are introduced as two people. They are one person (c3), so do not make their greetings
  echo each other.

## 4. Jokes and puzzles

- II_0051/0054/0056/0058: Ii breaks the fourth wall ("even the game's makers never thought anyone would go this far"; "get back to
  the main game"). Keep it.
- II_0062: he eats what he was picking from his nose. II_0059: caught in the bath.
- II_0070/0075: Titi's 変態ばい ("Pervert! Keep away!"). II_0077: Lalaila's "something nice" is a hundred slaps and a kick in the crotch.
- II_0076: Titi's overly frank toilet remark, which Sui blames her for though the player chose it; the same gag in II_0084 ("I didn't pick
  it!") and II_0068/0069 (Sui addresses the player; "Who are you talking to?").
- II2_0050: 絹を裂くような女の悲鳴 is a stock phrase. "Eeeek! A lady's blood-curdling scream!"
- HEISI_0008/0014: a rat is fried by the barrier, not the boy.
- KASUMI_0004: Ai names the group "Treasure Hunter Ai and her merry band"; Kasumi: "Since when?"
- TREDIAN_0091: "Question one!" / "One? So there are two and three?" / "Clever boy!"

Quiz answers (choices stay in the disc's order):

| Question | Choices | Correct |
|---|---|---|
| TREDIAN_0070 two staffs cross: what happens? | 0071 bad / 0072 happy / 0073 unknown | **0071** |
| TREDIAN_0077 which priest besides water stayed out of the judgment on Plen Arc? | 0078 wind / 0079 fire / 0080 sand | **0080** |
| TREDIAN_0083 name of the other chosen woman | 0084 ウェル / 0085 ウィル / 0086 ウェップ | **0085** |

The last one is a sound-alike joke: use "Well / Will / Whip" or similar near misses, with Will spelled exactly as elsewhere. The
hint in 0081 (burned by fire, toppled by wind) must fit the second question. In 0088 the "rod on her body" is a birthmark in the shape
of a rod; do not write "holds a rod".

## 5. Terms

| jp | proposed English | what it is |
|---|---|---|
| ムービーモード | Movie Mode | hidden viewer |
| 虎牢関 | Tiger Gate | fortress gate, named after the pass in Chinese history (or "Tiger Cage Gate" to match the Tiger Crest); one ruling needed |
| 虎の紋章 / 獅子の紋章 | Tiger Crest / Lion Crest (official) | the two keys of the gate |
| 紫 / 漆黒 / 褐色の短剣 | Violet / Ebony / Umber Dagger (official) | royal daggers, each opens doors of its colour |
| ウィルの鍵 | Key of Will (official) | opens the Door of Knowledge |
| たいまつ | Torch (official) | for the dark graveyard passage |
| 知識の扉 | Door of Knowledge | goal of era C |
| 首切り堂 / 大聖堂 | Beheading Hall / Cathedral | the same building; soldiers' nickname |
| 王侯騎士団 | Royal Knights | Lilean's order |
| タウン・ギルド | Town Guild | place with a guard post |
| 監視塔 / 記録室 | Watchtower / Record Room | gate area |
| 防御フィールド | defence field | electric barrier |
| ご神託 | oracle | Ii's paid hints |
| 大神官ウー | High Priest Uu | prisoner of Zazan |
| 旧世界 | the old world | destroyed civilisation |
| 神の杖 / 悪魔の杖 | Staff of God / Staff of the Devil (official) | the quiz's "two staffs". The official names mix wand and rod: rule on one word for 杖 in dialogue |
| さだめの地 | the Promised Land | Kasumi's goal |
| 電撃ウィップ | Shock Whip | Lilean's weapon (TEST_0035) |

## 6. Sample exchanges

1. II_0054 (Ii): 【イー】や、やるじゃない‥‥あたしを５０回も見つけるなんて。 / でもねぇ、１００回は会えないでしょ！
2. II_0077 (Lalaila): 【イー】い、イイことでごじゃるか！ / 【ラーライラ】そう。ピンタ１００発、股間蹴りという、とってもイイことを。
3. II2_0060 (Tatsuta): 【スィー】もしかすると、あなたが恐いんじゃないの？ / 【タツタ】このラブリーなオイラの、どこが恐いんでぃ！
4. HEISI2_0005 (hiding soldier): 【兵士】ちゃんと隠れていなくっちゃ。 / 根気よくこないと、オレ様とはなかなか会えないなんてことは、絶対誰にも言うなよ。
5. KASUMI_0004 (Kasumi, Ai): 【アイ】トレジャーハンター・アイと、その仲間たちよっ。 / 【カスミ】なんだそりゃ。
6. TREDIAN_0056 (Tredian): 【トレディアン】いいかい、あんたに会ったのは、これで\$6回目。あんたが答えを間違えたのは\$9回だよ。
