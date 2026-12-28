; Movie subtitles. The movies decode to 24-bit, which the game's text cannot be drawn on, so bitmaps made by
; tools/subtitles.py are painted into each decoded slice before it goes to video memory.
; Assembled in work/en after latin.asm (-equ SUBSEC n: the archive sector of the appended blob).
; The player keeps its two 11520-byte slice buffers at 80120000 and 80128000; the gap between holds this module
; (80123000, one sector) and the current movie's block (80123800, up to nine).
.psx
.open "program.bin", 0x8000F800

.org 0x80048498
    jal movie_stub          ; was: jal 0x80047D48, the movie player, a0 = movie number
.org 0x80048108
    jal blit                ; was: jal 0x8005C0F8, LoadImage of one 16 pixel slice
.org 0x80048164
    j grab                  ; was: lw v0,8(a0), the frame number of the sector header
    nop

; Retired glyph codes (the marker build keeps its phrase here and is never patched by this file).
.org 0x80011B80
.area 0x80
movie_stub:
    addiu sp,sp,-0x28
    sw ra,0x20(sp)
    sw a0,0x24(sp)
    jal 0x800672D0          ; CdPosToInt of the archive's first sector
    addiu a0,gp,0x310
    lui t0,(SUBSEC >> 16)
    ori t0,t0,(SUBSEC & 0xFFFF)
    addu a0,v0,t0
    jal 0x800671C0          ; CdIntToPos
    addiu a1,sp,0x10
stub_read:
    addiu a0,sp,0x10
    addiu a1,zero,1
    lui a2,0x8012
    ori a2,a2,0x3000
    jal 0x80065690          ; the game's CD read
    addiu a3,zero,0x80
    beqz v0,stub_read
    nop
stub_sync:
    jal 0x80065A40
    addiu a0,sp,0x18
    bgtz v0,stub_sync
    nop
    bltz v0,stub_read
    nop
    jal module
    lw a0,0x24(sp)
    lw a0,0x24(sp)
    lw ra,0x20(sp)
    j 0x80047D48
    addiu sp,sp,0x28
.endarea
.close

.create "module.bin", 0x80123000
module:                     ; a0 = movie number: read its block, if it has one
    addiu sp,sp,-0x30
    sw ra,0x28(sp)
    sw s0,0x20(sp)
    sw s1,0x24(sp)
    lui t0,0x8012
    ori t0,t0,0x3800
    sw zero,0(t0)           ; no cues until a block is in
    lui t0,0x8012
    ori t0,t0,0x3600        ; directory: u16 movie, u16 sectors, u32 sector in the blob; movie FFFF ends it
    ori t2,zero,0xFFFF
find:
    lhu t1,0(t0)
    nop
    beq t1,t2,leave
    nop
    bne t1,a0,find
    addiu t0,t0,8
    lhu s1,-6(t0)           ; sectors
    lw s0,-4(t0)            ; sector in the blob
    jal 0x800672D0
    addiu a0,gp,0x310
    lui t0,(SUBSEC >> 16)
    ori t0,t0,(SUBSEC & 0xFFFF)
    addu v0,v0,t0
    addu a0,v0,s0
    jal 0x800671C0
    addiu a1,sp,0x10
again:
    addiu a0,sp,0x10
    move a1,s1
    lui a2,0x8012
    ori a2,a2,0x3800
    jal 0x80065690
    addiu a3,zero,0x80
    beqz v0,again
    nop
sync:
    jal 0x80065A40
    addiu a0,sp,0x18
    bgtz v0,sync
    nop
    bltz v0,again
    nop
leave:
    lw ra,0x28(sp)
    lw s0,0x20(sp)
    lw s1,0x24(sp)
    jr ra
    addiu sp,sp,0x30

grab:                       ; a0 = sector header
    lw v0,8(a0)
    lui t0,0x8012
    sw v0,0x35FC(t0)        ; the word before the directory
    j 0x8004816C
    nop

blit:                       ; a0 = RECT of the slice, a1 = its pixels: 240 rows of 16 RGB24. Ends in LoadImage.
    lui t0,0x8012
    lw t2,0x35FC(t0)        ; frame
    ori t0,t0,0x3800
    lw t1,0(t0)             ; cues
    addiu t4,t0,4
cue:
    beqz t1,done
    nop
    lhu t5,0(t4)
    lhu t6,2(t4)
    addiu t1,t1,-1
    sltu t7,t2,t5
    bnez t7,cue
    addiu t4,t4,16
    sltu t7,t2,t6
    beqz t7,cue
    nop
    addiu t4,t4,-16
    lh t3,0(a0)             ; VRAM x: the frame buffers start at 0 and 480, 24 halfwords a slice
    nop
    slti t7,t3,480
    bnez t7,column
    nop
    addiu t3,t3,-480
column:
    addu t3,t3,t3
    addiu t7,zero,3
    divu zero,t3,t7
    mflo t3                 ; screen x of the slice
    lhu t5,4(t4)            ; cue x
    lhu t6,8(t4)            ; width
    lhu t8,6(t4)            ; y
    lhu t9,10(t4)           ; rows
    lw v0,12(t4)            ; offset of the bitmap in the block
    srl a2,t6,2             ; bytes a row
    addu v0,v0,t0
    addu t6,t5,t6           ; right edge of the cue
    addiu t7,t3,16
    sltu t4,t6,t7
    beqz t4,right
    nop
    move t7,t6              ; t7 = end column
right:
    sltu t4,t3,t5
    bnez t4,left
    move t6,t5              ; t6 = first column, if the cue starts inside the slice
    move t6,t3
left:
    sltu t4,t6,t7
    beqz t4,done
    addiu t4,zero,48
    multu t8,t4
    mflo v1
    addu v1,v1,a1           ; row of the slice
row:
    move t0,t6
pixel:
    subu a3,t0,t5
    srl t4,a3,2
    addu t4,v0,t4
    lbu t4,0(t4)
    andi a3,a3,3
    sll a3,a3,1
    srlv t4,t4,a3
    andi t4,t4,3
    beqz t4,next
    addiu t4,t4,-1          ; 0 outline, 1 letter
    subu t4,zero,t4
    andi t4,t4,0xF0         ; black or white
    subu a3,t0,t3
    sll t8,a3,1
    addu a3,a3,t8
    addu a3,v1,a3
    sb t4,0(a3)
    sb t4,1(a3)
    sb t4,2(a3)
next:
    addiu t0,t0,1
    sltu t4,t0,t7
    bnez t4,pixel
    nop
    addu v0,v0,a2
    addiu t9,t9,-1
    bnez t9,row
    addiu v1,v1,48
done:
    j 0x8005C0F8
    nop
.close
