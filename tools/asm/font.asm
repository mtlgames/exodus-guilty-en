; The proportional English font (data: tools/font.py). Included by patches.asm.
; The game's half-width printer drew 8x15 letters 10 pixels apart. Its functions are replaced where they stand:
; every letter takes 1 to 3 neighbouring columns of 8 pixels in the glyph page and steps by its own width, and the
; places that measured text as 10 pixels a letter ask text_width instead.
; FONTTAB: a word a character from space on, step << 24 | address of its data (tools/font.py, data()).

; --- a0 = owner (font number), a1 = columns. v0 = first of that many free neighbouring slots in one row, now taken, or -1
.org 0x80021AD0
.area 144, 0
alloc_full:                         ; the glyph page is full: tools/probes/boxes.lua and viewer.lua watch this address
    jr      ra
    li      v0, -1
alloc_cells:
    lui     t0, 0x801F              ; the slot table is at 0x801EC340: 0x220 halfwords, 32 a row, -1 = free
    li      v0, 0
    andi    t1, v0, 31
@@slot:
    addu    t1, t1, a1
    sltiu   t1, t1, 33
    beqz    t1, @@next
    sll     t1, v0, 1
    addu    t1, t1, t0
    move    t2, a1
@@test:
    lh      t3, -0x3CC0(t1)
    addiu   t2, t2, -1
    bgez    t3, @@next
    nop
    bnez    t2, @@test
    addiu   t1, t1, 2
@@take:
    addiu   t1, t1, -2
    addiu   a1, a1, -1
    bnez    a1, @@take
    sh      a0, -0x3CC0(t1)
    jr      ra
    nop
@@next:
    addiu   v0, v0, 1
    sltiu   t1, v0, 0x220
    bnez    t1, @@slot
    andi    t1, v0, 31
    b       alloc_full
    nop
.endarea

; --- a0, a1 = place in video memory, a2 = letter, a3 = font number: expand the letter to 4 bits a pixel and upload it
.org 0x80029400
.area 356, 0
draw_glyph:
    addiu   sp, sp, -208            ; 0x10..0xC3: up to 24x15 pixels (the game's own line buffer is too small)
    sw      ra, 200(sp)
    sh      a0, 0x10CC(gp)
    sh      a1, 0x10CE(gp)
    jal     0x80028E68              ; font record
    move    a0, a3
    lhu     t8, 0(v0)               ; ink
    lhu     t9, 2(v0)               ; paper
    jal     glyph_entry
    move    a0, a2
    lbu     t1, 0(v0)               ; columns
    addiu   t0, v0, 1
    addiu   t2, sp, 0x10
    li      t3, 15                  ; rows left; the first has no data
@@row:
    move    t4, t1
@@cell:
    li      v0, 15
    beq     t3, v0, @@expand
    li      t5, 0
    lbu     t5, 0(t0)
    addiu   t0, t0, 1
@@expand:
    li      t6, 0
    li      t7, 0
@@bit:
    andi    v1, t5, 1
    bnez    v1, @@pixel
    move    v1, t8
    move    v1, t9
@@pixel:
    sllv    v1, v1, t7
    or      t6, t6, v1
    addiu   t7, t7, 4
    sltiu   v0, t7, 32
    bnez    v0, @@bit
    srl     t5, t5, 1
    sw      t6, 0(t2)
    addiu   t4, t4, -1
    bnez    t4, @@cell
    addiu   t2, t2, 4
    addiu   t3, t3, -1
    bnez    t3, @@row
    sll     v0, t1, 1
    sh      v0, 0x10D0(gp)
    li      v0, 15
    sh      v0, 0x10D2(gp)
    lui     a0, 0x8009
    addiu   a0, a0, 0x2610          ; the rectangle just filled, gp + 0x10CC
    jal     0x8004BC64              ; LoadImage
    addiu   a1, sp, 0x10
    jal     0x8004B9B8              ; DrawSync(0): the buffer is on the stack
    move    a0, zero
    lw      ra, 200(sp)
    nop
    jr      ra
    addiu   sp, sp, 208
.endarea

; --- a0 = character. v0 = its data, v1 = its step in pixels. Changes nothing else but a0
.org 0x80029634
.area 80, 0
glyph_entry:
    addiu   v0, a0, -32
    sltiu   v1, v0, 95
    bnez    v1, @@known
    sll     v0, v0, 2
    li      v0, 0
@@known:
    li      v1, FONTTAB
    addu    v1, v1, v0
    lw      v0, 0(v1)
    lui     a0, 0x8000
    srl     v1, v0, 24
    sll     v0, v0, 8
    srl     v0, v0, 8
    jr      ra
    or      v0, v0, a0
.endarea

; --- a0 = character, a1 = font number: the letter printer
.org 0x80029928
.area 296, 0
print_letter:
    addiu   sp, sp, -0x30
    sw      ra, 0x28(sp)
    sw      s0, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    sw      s3, 0x1C(sp)
    sw      s4, 0x20(sp)
    sw      s5, 0x24(sp)
    andi    s3, a0, 0xFF
    move    s2, a1
    jal     0x80028E68
    move    a0, a1
    move    s1, v0                  ; s1 = font record
    jal     glyph_entry
    move    a0, s3
    li      t0, ' '
    beq     s3, t0, @@step          ; a space takes no sprite: a scene has 280 for everything
    move    s5, v1                  ; s5 = step
    lbu     s4, 0(v0)               ; s4 = columns
    move    a0, s2
    jal     alloc_cells
    move    a1, s4
    bltz    v0, @@step
    move    s0, v0
    jal     0x80029060              ; slot to x
    move    a0, s0
    sh      v0, 0xC(s1)
    jal     0x800290A0              ; slot to y
    move    a0, s0
    sh      v0, 0xE(s1)
    move    a1, v0
    lh      a0, 0xC(s1)
    move    a2, s3
    jal     draw_glyph
    move    a3, s2
    lh      a0, 0xC(s1)
    lh      a1, 0xE(s1)
    jal     0x80029564              ; make the sprite
    move    a2, s2
    beqz    v0, @@step
    move    s0, v0
    sll     v0, s4, 3
    sh      v0, 0x10(s0)            ; its width
    move    a0, s0
    jal     0x80029120              ; list it under this font
    move    a1, s2
    beqz    v0, @@step
    lbu     v0, 0x25(s1)
    lhu     v1, 0x18(s1)
    lhu     t0, 0x10(s1)
    sb      v0, 1(s0)               ; layer
    addu    v1, v1, t0
    sh      v1, 8(s0)               ; x
    lhu     v1, 0x1A(s1)
    lhu     t0, 0x12(s1)
    move    a0, s0
    addu    v1, v1, t0
    jal     0x80018518
    sh      v1, 0xA(s0)             ; y
    jal     0x80018530
    move    a0, s0
@@step:
    move    a0, s2
    b       print_letter_end
    move    a1, s5
.endarea

; --- a0 = font number, a1 = pixels: move the cursor, new row at the right edge. Then the end of print_letter
.org 0x80029AFC
.area 120, 0
print_letter_end:
    jal     0x80028E68              ; keeps a1
    nop
    lhu     v1, 0x10(v0)
    lhu     t0, 0x12(v0)
    addu    v1, v1, a1
    sh      v1, 0x10(v0)
    sh      v1, 0x14(v0)
    sh      t0, 0x16(v0)
    lh      t0, 0x1C(v0)
    nop
    slt     t0, v1, t0
    bnez    t0, @@done
    nop
    jal     0x80029B74
    move    a0, s2
    jal     0x80029B9C
    move    a0, s2
@@done:
    lw      ra, 0x28(sp)
    lw      s0, 0x10(sp)
    lw      s1, 0x14(sp)
    lw      s2, 0x18(sp)
    lw      s3, 0x1C(sp)
    lw      s4, 0x20(sp)
    lw      s5, 0x24(sp)
    jr      ra
    addiu   sp, sp, 0x30
.endarea

; --- a0 = text. v0 = its width in pixels, control codes and item names included (it replaces the choice list's counter
; of half-width cells). \$N (a number) counts as nothing: no measured text has one (tools/english_boxes.py checks)
.org 0x800218FC
.area 468, 0
text_width:
    li      v0, 0
    li      t2, 0                   ; where to go on after an item name
    li      t3, FONTTAB - 32 * 4 + 3
@@next:
    lbu     t0, 0(a0)
    addiu   a0, a0, 1
    beqz    t0, @@end
    sltiu   t1, t0, 0x80
    beqz    t1, @@wide
    li      t1, 0x5C                ; backslash
    beq     t0, t1, @@code
    sltiu   t1, t0, 0x20
    bnez    t1, @@next
    sll     t1, t0, 2
    addu    t1, t1, t3
    lbu     t1, 0(t1)
    b       @@next
    addu    v0, v0, t1
@@wide:
    addiu   a0, a0, 1
    b       @@next
    addiu   v0, v0, 20
@@end:
    beqz    t2, @@done
    move    a0, t2
    b       @@next
    li      t2, 0
@@done:
    jr      ra
    nop
@@code:
    lbu     t0, 0(a0)
    addiu   a0, a0, 1
    li      t1, 'b'
    beq     t0, t1, @@number
    li      t1, 'w'
    beq     t0, t1, @@number
    li      t1, '$'
    beq     t0, t1, @@number
    li      t1, 'i'
    bne     t0, t1, @@next
    nop
@@number:
    li      t4, 0
@@digit:
    lbu     t5, 0(a0)
    nop
    addiu   t5, t5, -'0'
    sltiu   t6, t5, 10
    beqz    t6, @@counted
    sll     t6, t4, 3
    sll     t4, t4, 1
    addu    t4, t4, t6
    addu    t4, t4, t5
    b       @@digit
    addiu   a0, a0, 1
@@counted:
    li      t1, 'i'
    bne     t0, t1, @@next
    lui     t5, 0x8009
    lh      t5, 0x2320(t5)          ; the option screen's item name column
    sll     t4, t4, 3
    beqz    t5, @@column
    lui     t6, 0x8007
    addiu   t4, t4, 4
@@column:
    addu    t4, t4, t6
    move    t2, a0
    lw      a0, 0x2C38(t4)          ; item names, 8 bytes an item
    b       @@next
    nop
.endarea

; the place label, right-aligned at x 560: its box follows the width
.org 0x8002FED4
    jal     text_width
.org 0x8002FEF4
    move    v1, s0
    nop
.org 0x8002FEFC
    nop

; the choice list: 6 pixels more than the longest answer, as before
.org 0x80021E44
    nop
    move    v1, a1
    nop
    nop
.org 0x80021E58
    addiu   v1, v1, 6

; the lists with stored rows (era, system and slot menus, puzzle questions)
.org 0x80043768
    jal     text_width
.org 0x80043794
    addiu   v0, zero, 1

; the item window: name and description, each centred
.org 0x80041220
    jal     text_width
.org 0x80041228
    move    v1, v0
    nop
.org 0x80041234
    nop
.org 0x80041264
    jal     text_width
.org 0x8004126C
    move    v1, v0
    nop
.org 0x80041278
    nop
; .. and the window is wider, for the longest description: x 36 to 604 instead of 80 to 560
.org 0x80077B50
    .halfword 36
.org 0x80077B54
    .halfword 568

; the message log broke a row after 50 characters; every row is already broken by width
.org 0x8002B3C4
    slti    v0, v0, 0x78

; numbers (\$N) in the font's own digits, not full-width ones: in the text box ..
.org 0x8002A7A8
    jal     0x8002A180
; .. and in the message log: zero, then any other number
.org 0x8002B870
    jal     0x8002B36C
    addiu   a1, zero, '0'
.org 0x8002B87C
    nop
    nop
.org 0x8002B8A0
    nop
    nop
.org 0x8002B8B0
    addiu   a1, a1, '0'
    jal     0x8002B36C
