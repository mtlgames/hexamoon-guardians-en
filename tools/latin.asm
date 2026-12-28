; Assemble in work/marker (-equ MARKER 1) or work/en (-equ MARKER 0). Use the retired kanji lookup area, never a
; BSS gap. 0x80011AC0..0x8001277C held the codes of the 1,600 glyphs the English font no longer searches.
.psx
.open "program.bin", 0x8000F800
.org 0x80011AC0
.dh 0xffff                 ; keep first 128 SJIS codes searchable
.org 0x80011B00
widths:
.incbin "widths.bin"
.if MARKER
.org 0x80011B80
phrase:
.incbin "phrase.bin"
.else
.org 0x80011D80
ends:                      ; u16 end of each dictionary entry, after a leading 0
.incbin "ends.bin"
.org 0x80011F80
words:                     ; 0x600 bytes, up to the parse scratch
.incbin "words.bin"
.endif

.org 0x80011C00
.area 0x180
lookup:
    sltiu t1,a0,0x100
    beqz t1,legacy
    move t0,a0
    j 0x8002D368
    lui v0,0x4a4d
legacy:
    ori v0,zero,0xf040
    sltu t1,a0,v0
    bnez t1,search
    subu t0,a0,v0
    addiu t0,t0,0x6d2
    j 0x8002D368
    lui v0,0x4a4d
search:
    j 0x8002D2D8
    move t1,zero

advance:
    lhu t0,0(s1)
    addiu v0,a0,12
    sltiu t1,t0,0x100
    beqz t1,modifier
    lui t1,0x8001
    addu t1,t1,t0
    lbu t0,0x1a80(t1)
    nop
    addu v0,a0,t0
modifier:
    addiu t1,zero,3
    bne a1,t1,spacing
    nop
    addiu v0,v0,6
spacing:
    j 0x8002D7DC
    nop

; Expand DF,n before parsing: to the first n characters of the marker pangram, or to dictionary entry n.
; r.a0 at E19C still addresses the source for warp.lua. No nested parser calls.
expand:
    move t0,a0
    lui a0,0x8001
    addiu a0,a0,0x2580
    move t1,a0
    addiu t2,zero,0xdf
nextbyte:
    beq t0,a1,done
    nop
    lbu t3,0(t0)
    addiu t0,t0,1
    beq t3,t2,code
    nop
    sb t3,0(t1)
    j nextbyte
    addiu t1,t1,1
code:
    lbu t3,0(t0)
    addiu t0,t0,1
.if MARKER
    lui t4,0x8001
    addiu t4,t4,0x1b80
copyloop:
    lbu t5,0(t4)
    addiu t4,t4,1
    sb t5,0(t1)
    addiu t3,t3,-1
    bnez t3,copyloop
    addiu t1,t1,1
.else
    sll t3,t3,1
    lui t4,0x8001
    addu t4,t4,t3
    lhu t5,0x1d7e(t4)      ; ends[n-1]
    lhu t6,0x1d80(t4)      ; ends[n]
    lui t4,0x8001
    addiu t4,t4,0x1f80
    addu t6,t4,t6
    addu t4,t4,t5
copyloop:
    lbu t5,0(t4)
    addiu t4,t4,1
    sb t5,0(t1)
    bne t4,t6,copyloop
    addiu t1,t1,1
.endif
    j nextbyte
    nop
done:
    move a1,t1
    j 0x8002E1A4
    sw s4,0x20(sp)
.endarea

.org 0x8002D2D0
    j lookup
    move t3,a1
.org 0x8002D7C4
    j advance
    lhu a0,-0x5020(a3)
.org 0x8002D4DC
    addiu v0,v0,-1          ; horizontal wrap at the right edge, preflight by pixels
.org 0x8002ED28
    j 0x8002ED14            ; scan one byte at a time
    nop
.org 0x8002E19C
    j expand
    addiu sp,sp,-0x30
.org 0x8002E630
    addiu a0,a0,-1          ; single byte becomes a u16 glyph record
    nop
    nop
.org 0x8002E884
    sb zero,2(v0)           ; C variables still store pairs, now 00 xx
    move v0,a0
.org 0x8002E8A4
    nop
.close
