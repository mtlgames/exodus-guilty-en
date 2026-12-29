; Movie captions (data laid out by tools/movie.py). Included by patches.asm.
; The movie player uploads each decoded frame as 16-pixel-wide vertical strips (24-bit pixels, 48 bytes a row), from
; the interrupt that also feeds the decoder. Time spent here costs movie frames (tools/probes/movie_frames.lua), so
; the caption is drawn into a strip only once for each of the two frame buffers. After that the strip is uploaded
; in two parts, above and below the panel, and the caption stays on the screen.

; after the player builds "\MOVxx\MOVxx.STR;1": remember the movie number
.org 0x800399D0
    jal     cap_name

; the strip upload: a0 = rectangle, a1 = pixels
.org 0x80039744
    jal     cap_draw

.org CAPCODE
.area CAPEND - CAPCODE, 0

cap_name:
    addiu   sp, sp, -24
    sw      ra, 16(sp)
    jal     0x80048C5C              ; sprintf, arguments untouched
    nop
    move    t0, s0                  ; the file name
    li      t2, '.'
@@scan:
    lbu     t1, 0(t0)
    addiu   t0, t0, 1
    beqz    t1, @@none
    nop
    bne     t1, t2, @@scan
    nop
    lbu     t1, -3(t0)
    lbu     t2, -2(t0)
    addiu   t1, t1, -'0'
    addiu   t2, t2, -'0'
    sltiu   t3, t1, 10
    sltiu   t4, t2, 10
    and     t3, t3, t4
    beqz    t3, @@none
    sll     t3, t1, 3
    sll     t1, t1, 1
    addu    t1, t1, t3              ; tens * 10
    b       @@store
    addu    t1, t1, t2
@@none:
    li      t1, 0
@@store:
    li      t3, CAPSTATE
    sw      t1, 0(t3)
    sw      zero, 4(t3)
    lw      ra, 16(sp)
    nop
    jr      ra
    addiu   sp, sp, 24

; t3 = caption entry: u8 movie, 0, u16 first, last, x0, x1, u8 y0, y1, u32 rows
; CAPSTATE: movie number, caption on the screen, the strips (one bit each) that show it in either frame buffer
cap_draw:
    li      t9, CAPSTATE
    lw      t0, 0xCA4(gp)           ; 24-bit movie
    lw      t1, 0(t9)
    beqz    t0, @@tail
    lw      t2, 0xCE8(gp)           ; frame number from the stream
    beqz    t1, @@tail
    nop
    li      t3, CAPS
@@find:
    lbu     t4, 0(t3)
    lhu     t5, 2(t3)
    lhu     t6, 4(t3)
    beqz    t4, @@nocap
    nop
    bne     t4, t1, @@next
    sltu    t7, t2, t5
    bnez    t7, @@next
    sltu    t7, t6, t2
    beqz    t7, @@found
    nop
@@next:
    b       @@find
    addiu   t3, t3, 16
@@nocap:
    b       @@tail
    sw      zero, 4(t9)

@@found:
    lw      t0, 4(t9)
    nop
    beq     t0, t3, @@known
    nop
    sw      t3, 4(t9)
    sw      zero, 8(t9)
    sw      zero, 12(t9)
@@known:
    lhu     t0, 0(a0)               ; strip x in the frame buffer, 3 halfwords per 2 pixels
    li      t1, 3
    sll     t0, t0, 1
    divu    zero, t0, t1
    mflo    t8                      ; t8 = first pixel column of the strip
    lhu     t4, 6(t3)               ; x0
    lhu     t5, 8(t3)               ; x1
    addiu   t0, t8, 16
    slt     t1, t4, t0
    beqz    t1, @@tail              ; strip left of the panel
    slt     t1, t8, t5
    beqz    t1, @@tail              ; right of it
    slt     t1, t8, t4
    bnez    t1, @@draw              ; the panel's edge is inside the strip: draw it every time
    slt     t1, t5, t0
    bnez    t1, @@draw
    lhu     t1, 2(a0)               ; y: 0 or 240, the frame buffer
    srl     t0, t8, 4
    sltu    t1, zero, t1
    sll     t1, t1, 2
    addu    t9, t9, t1
    li      t1, 1
    sllv    t1, t1, t0
    lw      t2, 8(t9)
    nop
    and     t0, t2, t1
    beqz    t0, @@draw
    or      t2, t2, t1

    ; the caption is on the screen: upload what is above and below it
    addiu   sp, sp, -40
    sw      ra, 36(sp)
    sw      s0, 32(sp)
    sw      s1, 28(sp)
    sw      a1, 24(sp)
    lw      t0, 0(a0)               ; x, y
    lhu     t1, 4(a0)               ; w
    lhu     s1, 6(a0)               ; h
    lbu     t2, 10(t3)              ; y0
    lbu     s0, 11(t3)              ; y1
    sw      t0, 16(sp)
    sh      t1, 20(sp)
    sh      t2, 22(sp)
    jal     0x8004BC64              ; LoadImage copies the rectangle into its queue
    addiu   a0, sp, 16
    lhu     t0, 18(sp)
    lw      a1, 24(sp)
    addu    t0, t0, s0
    sh      t0, 18(sp)
    subu    t1, s1, s0
    sh      t1, 22(sp)
    sll     t0, s0, 5
    sll     t1, s0, 4
    addu    t0, t0, t1
    addu    a1, a1, t0
    jal     0x8004BC64
    addiu   a0, sp, 16
    lw      ra, 36(sp)
    lw      s0, 32(sp)
    lw      s1, 28(sp)
    jr      ra
    addiu   sp, sp, 40

@@draw:
    ; t2 is only written back for a strip the panel covers in full (the edge strips come here before 8(t9) is read)
    slt     t0, t8, t4
    bnez    t0, @@edge
    addiu   t1, t8, 16
    slt     t0, t5, t1
    bnez    t0, @@edge
    nop
    sw      t2, 8(t9)
@@edge:
    addiu   sp, sp, -16
    sw      s0, 0(sp)
    sw      s1, 4(sp)
    sw      s2, 8(sp)
    move    s0, t8

    ; fill the panel: columns max(x0, s0) .. min(x1, s0 + 16), rows y0 .. y1
    lbu     t6, 10(t3)
    lbu     t7, 11(t3)
    addiu   t8, s0, 16
    slt     t0, t4, s0
    beqz    t0, @@left
    slt     t0, t8, t5
    move    t4, s0
@@left:
    beqz    t0, @@right
    nop
    move    t5, t8
@@right:
    subu    t5, t5, t4              ; columns
    subu    t4, t4, s0
    sll     t0, t4, 1
    addu    t4, t0, t4              ; first byte in a row
    sll     t0, t5, 1
    addu    t5, t0, t5              ; bytes, a multiple of 12
    sll     t0, t6, 5
    sll     t1, t6, 4
    addu    t0, t0, t1
    addu    t0, t0, a1
    addu    t0, t0, t4              ; t0 = first byte of the panel
    li      t4, 0x06060606          ; near black: a shaded picture still let the Japanese be read
@@panelrow:
    move    t1, t0
    addu    t2, t0, t5
@@panelword:
    addiu   t1, t1, 4
    bne     t1, t2, @@panelword
    sw      t4, -4(t1)
    addiu   t6, t6, 1
    bne     t6, t7, @@panelrow
    addiu   t0, t0, 48

    lw      s1, 12(t3)              ; rows: x (2 bytes), y, characters, 0; y = 0 ends
    li      t9, 0xE8
@@line:
    lbu     t4, 0(s1)
    lbu     t0, 1(s1)
    lbu     s2, 2(s1)               ; y
    sll     t0, t0, 8
    beqz    s2, @@done
    or      t4, t4, t0              ; t4 = x
    addiu   s1, s1, 3
@@char:
    lbu     t0, 0(s1)
    addiu   s1, s1, 1
    beqz    t0, @@line
    nop
    addiu   t0, t0, -32
    sll     t0, t0, 2
    li      t1, GLYPHS
    addu    t0, t0, t1
    lw      t5, 0(t0)               ; t5 = glyph: width, 0, 14 row masks
    nop
    lbu     t6, 0(t5)               ; width
    subu    t7, t4, s0              ; glyph left edge inside the strip
    addu    t0, t7, t6
    blez    t0, @@advance
    slti    t0, t7, 16
    beqz    t0, @@advance
    nop
    sll     t0, s2, 5
    sll     t1, s2, 4
    addu    t0, t0, t1
    addu    t8, t0, a1              ; t8 = row start in the strip
    li      v1, 14
    addiu   t5, t5, 2
@@row:
    lhu     v0, 0(t5)
    addiu   t5, t5, 2
    move    t1, t7                  ; column
@@bit:
    beqz    v0, @@rowend
    andi    t0, v0, 1
    beqz    t0, @@nopixel
    sltiu   t0, t1, 16
    beqz    t0, @@nopixel
    sll     t0, t1, 1
    addu    t0, t0, t1
    addu    t0, t0, t8
    sb      t9, 0(t0)
    sb      t9, 1(t0)
    sb      t9, 2(t0)
@@nopixel:
    srl     v0, v0, 1
    b       @@bit
    addiu   t1, t1, 1
@@rowend:
    addiu   v1, v1, -1
    bnez    v1, @@row
    addiu   t8, t8, 48
@@advance:
    b       @@char
    addu    t4, t4, t6

@@done:
    lw      s0, 0(sp)
    lw      s1, 4(sp)
    lw      s2, 8(sp)
    addiu   sp, sp, 16
@@tail:
    j       0x8004BC64              ; LoadImage, returns to the caller of cap_draw
    nop

; a0 = bytes typed (2 a letter), t0 = 16 * a0. Returns a0 = the cursor's x on the password screen, 26 pixels a letter.
password_cursor:
    sll     t1, a0, 1
    subu    t0, t0, t1
    subu    a0, t0, a0
    jr      ra
    addiu   a0, a0, PASSX
.endarea
