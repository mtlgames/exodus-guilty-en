; Code changes for the English build (assembled by tools/insert.py with armips).
; -equ PASSBUF / PASSSPR: free RAM inside the EXE's text blocks, both in 0x80010000-0x80017FFF.
.psx
.open EXE_IN, EXE_OUT, 0x8000F800
PASSX equ 0xD6  ; password screen: x of the first typed letter

; "Tiger Gate": the location copy at 0x80022EB0 took 7 bytes (a 3-kanji name), English needs 11. The source
; string is 4-byte aligned after relocation, so copy three words.
.org 0x80022EB0
    lw      a0, 0(a3)
    lw      a1, 4(a3)
    sw      a0, 0(a2)
    sw      a1, 4(a2)
    lw      a0, 8(a3)
    nop
    sw      a0, 8(a2)

; Memory card title: "EG(0) %s %s %s" takes era, name and the play time (the location is left out: the title is 32
; full-width characters).
.org 0x8003A4EC
    sw      s3, 0x10(sp)

; Password entry: 8 letters instead of 6. The 12-byte buffer and the 6 sprite pointers right after it move here.
.org 0x80042EC4
    addiu   v1, zero, 0x11
.org 0x80042ECC
    lui     v0, 0x8001
    addiu   v0, v0, PASSBUF & 0xFFFF
    addiu   v0, v0, 0x11
.org 0x80042EEC
    lui     s4, 0x8001
.org 0x80042EF4
    addiu   s1, s4, PASSBUF & 0xFFFF
.org 0x80043310
    addiu   a0, s4, PASSBUF & 0xFFFF

; backspace shifts 14 bytes and clears the last two
.org 0x80042F98
    slti    v0, a0, 0x0E
.org 0x80042FA0
    lui     v0, 0x8001
    addiu   a1, v0, (PASSBUF + 2) & 0xFFFF
.org 0x80042FBC
    slti    v0, a0, 0x0E
.org 0x80042FCC
    sb      zero, 0x0E(s1)
.org 0x80042FD4
    sb      zero, 0x0F(s1)

; limits: 16 bytes
.org 0x8004306C
    slti    v0, v0, 0x10
.org 0x800430B0
    slti    v0, v1, 0x10

; 8 letter sprites of 26 pixels instead of 6 of 34 (32 apart): the row fills the white field, x 214 to 422
.org 0x80042984
    addiu   s2, zero, PASSX
.org 0x800429CC
    addiu   v0, zero, 26
.org 0x800429F0
    addiu   s2, s2, 26
.org 0x80042988
    lui     v0, 0x8001
    addiu   s1, v0, PASSSPR & 0xFFFF
.org 0x800429F4
    slti    v0, s3, 8
.org 0x80042A30
    lui     v0, 0x8001
.org 0x80042A38
    addiu   s0, v0, PASSSPR & 0xFFFF
.org 0x80042A60
    slti    v0, s1, 8
.org 0x80042A98
    lui     v0, 0x8001
.org 0x80042AA0
    addiu   s0, v0, PASSSPR & 0xFFFF
.org 0x80042AC4
    slti    v0, s1, 8
.org 0x80042B10
    lui     v0, 0x8001
    addiu   s2, v0, PASSSPR & 0xFFFF
; the cursor behind the letters: a0 = bytes typed, 2 a letter (password_cursor is in captions.asm)
.org 0x80042E24
    sw      ra, 0x10(sp)
    jal     password_cursor
    sll     t0, a0, 4
    lw      v1, 0xE3C(gp)
    addiu   v0, zero, 0x2C
    sh      a0, 8(v1)

; Half-width letters: spaces take no sprite (print_letter is in captions.asm, where there is room).
.org 0x8002A034
    jal     print_letter

; Message log: 6 rows instead of 8. The fullest 6 rows of the script take 249 sprites; the scene leaves 271 of the 280,
; fewer with a long place label (tools/pictures.py, case "log").
.org 0x8002B938
    slti    v0, a3, 7
.org 0x8002B94C
    addiu   s1, a3, -6
.org 0x8002B950
    addiu   s2, zero, 6
.org 0x8002BA14
    addiu   s1, s1, 6
.org 0x8002BA4C
    addiu   s1, s1, -6

.include "captions.asm"

.close
