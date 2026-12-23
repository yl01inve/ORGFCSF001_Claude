; Copyright (C) 2026 YuLiangSun
; SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
; ZANKON - original samurai duel for NROM-256 (mapper 0). No mapper, no expansion audio, no PRG-RAM.
.macpack longbranch
.include "charmap.inc"

BTN_A=$80
BTN_B=$40
BTN_SEL=$20
BTN_START=$10
BTN_UP=$08
BTN_DOWN=$04
BTN_LEFT=$02
BTN_RIGHT=$01

FLOOR=212
MINX=24
MAXX=232
MAXHP=96
MAXRAGE=64
JUMPLEN=36

ST_FREE=0
ST_JUMP=1
ST_ATTACK=2
ST_HIT=3
ST_BLOCK=4
ST_DOWN=5
ST_DASH=6
ST_FALL=7
ST_WIN=8
ST_DEAD=9

G_TITLE=0
G_SELECT=1
G_INTRO=2
G_FIGHT=3
G_KO=4
G_MATCH=5

M_LIGHT=0
M_HEAVY=1
M_THRUST=2
M_LOW=3
M_SWEEP=4
M_AIR=5
M_WAVE=6
M_RUSH=7
M_SUPER=8
M_THROW=9

F_LOW=$01
F_HIGH=$02
F_KD=$04
F_HEAVY=$08
F_PROJ=$10
F_THROW=$20
F_AIR=$40

.segment "HEADER"
  .byte $4E,$45,$53,$1A, 2, 1, $00, $00      ; "NES": 32K PRG, 8K CHR, mapper 0
.segment "CHARS"
  .incbin "chr.bin"

.segment "ZEROPAGE"
; --- system
frame:     .res 1
nmi_ready: .res 1
ppumask_v: .res 1
ppuctrl_v: .res 1      ; $90: background uses table 1; $80: table 0 (top of the select screen)
shake:     .res 1
rng:       .res 2
ptr:       .res 2
ptr2:      .res 2
tmp:       .res 4
pad:       .res 2
padprev:   .res 2
padnew:    .res 2
oam_i:     .res 1
m_ox:      .res 1
m_oy:      .res 1
m_face:    .res 1
m_pal:     .res 1
m_dx:      .res 1
m_dy:      .res 1
m_tile:    .res 1
m_attr:    .res 1
vlen:      .res 1
; --- game
gstate:    .res 1
gtimer:    .res 1
mode:      .res 1      ; 0 = 1P vs CPU, 1 = 2P, 2 = CPU vs CPU
level:     .res 1      ; CPU strength 0..2
paused:    .res 1
demo:      .res 1
idle_t:    .res 2
round:     .res 1
clock:     .res 1
clock_sub: .res 1
hitstop:   .res 1
o:         .res 1      ; index of the other fighter
; --- fighters (arrays of two)
px:        .res 2
ph:        .res 2
pface:     .res 2
pstate:    .res 2
ptimer:    .res 2
pmove:     .res 2
phit:      .res 2
hp:       .res 2
prage:     .res 2
pchar:     .res 2
pwins:     .res 2
pvx:       .res 2
psub:      .res 2
ppose:     .res 2
phold:     .res 2
pnew:      .res 2
pcrouch:   .res 2
pinv:      .res 2
tap_dir:   .res 2
tap_t:     .res 2
down_t:    .res 2
jused:     .res 2      ; air attack already used this jump
ai_t:      .res 2
ai_pad:    .res 2
ai_cmd:    .res 2
res:       .res 2
jact:      .res 2      ; projectiles
jx:        .res 2
jdir:      .res 2
fx_type:   .res 3
fx_x:      .res 3
fx_y:      .res 3
fx_t:      .res 3
; --- sound
mus_on:    .res 1
mus_t:     .res 1
mus_step:  .res 1
sfx_p:     .res 1
sfx_pt:    .res 1
sfx_nt:    .res 1

.segment "BSS"
vbuf:      .res 128    ; [hi, lo, len, data...]*  hi=0 ends
msgbuf:    .res 16

.segment "CODE"
reset:
  sei
  cld
  ldx #$40
  stx $4017
  ldx #$FF
  txs
  inx
  stx $2000
  stx $2001
  stx $4010
  bit $2002
: bit $2002
  bpl :-
  txa
: sta $00,x
  sta $0100,x
  sta $0300,x
  sta $0400,x
  sta $0500,x
  sta $0600,x
  sta $0700,x
  inx
  bne :-
: bit $2002
  bpl :-
  lda #$1D
  sta rng
  lda #$A7
  sta rng+1
  lda #1
  sta level
  sta pchar+1
  jsr sound_init
  lda #%10010000
  sta ppuctrl_v
  jsr goto_title

main_loop:
: lda nmi_ready
  bne :-
  lda gstate
  cmp #G_SELECT
  bne :+
  jsr split_select
: jsr read_pads
  jsr rand
  lda #0
  sta vlen
  sta vbuf
  lda gstate
  asl
  tax
  lda states+1,x
  pha
  lda states,x
  pha
  php
  rti                       ; jump table dispatch
after_state:
  lda gstate
  cmp #G_INTRO
  bcc @nofx
  jsr stage_fx
@nofx:
  lda gstate
  beq :++
  cmp #G_SELECT
  bne :+
  jsr draw_select
  jmp @done
: jsr draw_all
  jmp @done
: jsr draw_title
@done:
  lda #1
  sta nmi_ready
  jmp main_loop
states:
  .word st_title, st_select, st_intro, st_fight, st_ko, st_match

nmi:
  pha
  txa
  pha
  tya
  pha
  lda nmi_ready
  beq @audio
  lda #0
  sta $2003
  lda #>$0200
  sta $4014
  ldx #0
@blk:
  lda vbuf,x
  beq @flushed
  bit $2002
  sta $2006
  lda vbuf+1,x
  sta $2006
  ldy vbuf+2,x
  inx
  inx
  inx
@byte:
  lda vbuf,x
  sta $2007
  inx
  dey
  bne @byte
  beq @blk
@flushed:
  lda #0
  sta vbuf
  bit $2002
  lda ppuctrl_v
  sta $2000
  lda #0
  sta $2005
  lda shake
  beq @noshake
  dec shake
  and #2
  clc
  adc #1
@noshake:
  sta $2005
  lda ppumask_v
  sta $2001
  lda #0
  sta nmi_ready
@audio:
  lda ppumask_v            ; never touch the PPU while a screen is loading
  beq :+
  lda ppuctrl_v            ; also on lag frames, so the split starts from the right table
  sta $2000
:
  inc frame
  jsr sound_tick
  pla
  tay
  pla
  tax
  pla
irq:
  rti

; ------------------------------------------------------------ utilities
read_pads:
  lda pad
  sta padprev
  lda pad+1
  sta padprev+1
@again:
  jsr strobe
  lda pad
  sta tmp
  lda pad+1
  sta tmp+1
  jsr strobe               ; read twice: DMC DMA can corrupt a read
  lda pad
  cmp tmp
  bne @again
  lda pad+1
  cmp tmp+1
  bne @again
  ldx #1
: lda padprev,x
  eor #$FF
  and pad,x
  sta padnew,x
  dex
  bpl :-
  rts
strobe:
  lda #1
  sta $4016
  sta pad+1
  lsr
  sta $4016
: lda $4016
  and #3
  cmp #1
  rol pad
  lda $4017
  and #3
  cmp #1
  rol pad+1
  bcc :-
  rts

rand:                      ; 16-bit Galois LFSR, returns A
  ldy #3
: lda rng
  asl
  rol rng+1
  bcc :+
  eor #$39
: sta rng
  dey
  bne :--
  lda rng
  eor rng+1
  rts

; queue one VRAM block: A=hi Y=lo tmp=len, data from (ptr)
vpush:
  ldx vlen
  sta vbuf,x
  tya
  sta vbuf+1,x
  lda tmp
  sta vbuf+2,x
  ldy #0
: lda (ptr),y
  sta vbuf+3,x
  inx
  iny
  cpy tmp
  bne :-
  inx
  inx
  inx
  stx vlen
  lda #0
  sta vbuf,x
  rts

; ------------------------------------------------------------ screen loading (rendering off)
screen_off:
: lda nmi_ready
  bne :-
  lda #0
  sta $2001
  sta ppumask_v
  sta shake
  rts
screen_on:
  lda #0
  sta vlen
  sta vbuf
  lda #%00011110
  sta ppumask_v
  lda ppuctrl_v
  sta $2000
  rts
split_select:              ; wait for sprite 0 on the divider, then show table 1 below it
: bit $2002                ; flag from the previous frame clears on the pre-render line
  bvs :-
  ldx #0
  ldy #16                  ; timeout, so a missed hit cannot hang the game
: bit $2002
  bvs :+
  dex
  bne :-
  dey
  bne :-
: lda #%10010000
  sta $2000
  rts
load_nametable:            ; (ptr) -> $2000
  bit $2002
  lda #$20
  sta $2006
  lda #0
  sta $2006
  ldx #4
  ldy #0
: lda (ptr),y
  sta $2007
  iny
  bne :-
  inc ptr+1
  dex
  bne :-
  rts
load_palettes:             ; uses the stage owner, pchar+1
  lda pchar+1
  asl
  asl
  asl
  asl
  tax
  ldy #16
  bit $2002
  lda #$3F
  sta $2006
  lda #0
  sta $2006
: lda bg_pals,x
  sta $2007
  inx
  dey
  bne :-
  ldx #0
: lda #$0F
  sta $2007
  sta $2007
  jsr cloth
  sta $2007
  lda #$36
  sta $2007
  inx
  cpx #2
  bne :-
  ldx #0
: lda spr_pals,x
  sta $2007
  inx
  cpx #8
  bne :-
  rts
cloth:                     ; A = cloth colour of fighter X
  ldy pchar,x
  lda char_color,y
  cpx #1
  bne :+
  cpy pchar
  bne :+
  lda #$14                 ; mirror match: second player in purple
: rts
bg_pals:                   ; one set per stage: HUD, sky, middle, ground
  .byte $0F,$30,$16,$27, $0F,$07,$16,$37, $0F,$07,$16,$37, $0F,$07,$17,$27   ; HAYATO: sunset
  .byte $0F,$30,$16,$27, $0F,$06,$16,$27, $0F,$07,$16,$37, $0F,$2D,$00,$10   ; SHIZUKA: maples
  .byte $0F,$30,$16,$27, $0F,$09,$1A,$38, $0F,$09,$1A,$2A, $0F,$0B,$09,$19   ; KAGE: bamboo
  .byte $0F,$30,$16,$27, $0F,$04,$13,$30, $0F,$04,$13,$30, $0F,$0C,$2D,$00   ; GOUKI: storm
select_pals:               ; one per portrait: ink, cloth, skin, white
  .byte $0F,$12,$36,$30, $0F,$16,$36,$30, $0F,$1A,$36,$30, $0F,$00,$36,$30
spr_pals:
  .byte $0F,$0F,$10,$30, $0F,$16,$27,$30

; ------------------------------------------------------------ title
goto_title:
  jsr screen_off
  lda #G_TITLE
  sta gstate
  sta paused
  sta demo
  sta idle_t
  sta idle_t+1
  sta round
  lda #%10010000
  sta ppuctrl_v
  lda #<nt_title
  sta ptr
  lda #>nt_title
  sta ptr+1
  jsr load_nametable
  jsr load_palettes
  bit $2002
  lda #$3F
  sta $2006
  lda #$00
  sta $2006
  ldx #0
: lda title_pal,x
  sta $2007
  inx
  cpx #4
  bne :-
  lda #1
  jsr music_start
  jmp screen_on
title_pal: .byte $0F,$07,$16,$30

st_title:
  lda padnew
  and #BTN_DOWN|BTN_SEL
  beq :+
  inc mode
  lda #2
  jsr sfx
  lda #0
  sta idle_t
  sta idle_t+1
: lda padnew
  and #BTN_UP
  beq :+
  dec mode
  lda #2
  jsr sfx
: lda mode
  bpl :+
  lda #2
  sta mode
: cmp #3
  bcc :+
  lda #0
  sta mode
: inc idle_t
  bne :+
  inc idle_t+1
: lda padnew
  and #BTN_START|BTN_A
  beq :+
  jsr goto_select
  jmp after_state
: lda idle_t+1
  cmp #3                    ; ~13s idle: attract mode
  bcc :+
  lda #1
  sta demo
  lda #2
  sta mode
  jsr rand
  and #3
  sta pchar
  jsr rand
  and #3
  sta pchar+1
  jsr new_match
: jmp after_state

draw_title:
  jsr oam_clear
  lda mode
  asl
  asl
  asl
  asl
  clc
  adc #148
  sta m_oy
  lda #72
  sta m_ox
  lda #0
  sta m_face
  sta m_pal
  ldx #6
  jsr draw_fx_meta
  rts

; ------------------------------------------------------------ select
goto_select:
  jsr screen_off
  lda #G_SELECT
  sta gstate
  lda #0
  sta round
  sta demo
  jsr reset_fighters
  lda #<nt_select
  sta ptr
  lda #>nt_select
  sta ptr+1
  jsr load_nametable
  bit $2002
  lda #$3F
  sta $2006
  lda #0
  sta $2006
  ldx #0
: lda select_pals,x
  sta $2007
  inx
  cpx #16
  bne :-
  ldx #0
: lda select_cursor_pals,x
  sta $2007
  inx
  cpx #16
  bne :-
  jsr draw_select          ; sprite 0 must be in OAM before the first split
  lda #0
  sta $2003
  lda #>$0200
  sta $4014
  lda #%10000000
  sta ppuctrl_v
: bit $2002                ; switch rendering on inside vblank
  bpl :-
  jmp screen_on
select_cursor_pals:        ; sprite palettes: 1P gold, 2P cyan
  .byte $0F,$0F,$10,$28, $0F,$0F,$10,$2C, $0F,$0F,$10,$30, $0F,$0F,$10,$30
; Palette animation: costs no CHR tiles. A few bytes of VRAM queue every 4th frame.
stage_fx:
  lda frame
  and #3
  bne @done
  lda pchar+1
  cmp #3
  beq @storm
  cmp #1
  bne @done
  ldx #0                   ; SHIZUKA: candle light behind the paper windows
  lda frame
  and #$6C
  cmp #$24
  bne :+
  inx
: lda #<candle
  sta ptr
  lda #>candle
  sta ptr+1
  txa
  clc
  adc ptr
  sta ptr
  bcc :+
  inc ptr+1
: ldy #$0B
  jmp @one
@storm:                    ; GOUKI: the bolt is hidden until it strikes, twice every ~4s
  ldx #0
  ldy frame
  cpy #8
  bcc @flash
  cpy #16
  bcc :+
  cpy #24
  bcs :+
@flash:
  ldx #4
: stx tmp+3
  lda #<storm_sky
  clc
  adc tmp+3
  sta ptr
  lda #>storm_sky
  adc #0
  sta ptr+1
  lda #2                   ; colours 1-2 only: colour 3 is the message text
  sta tmp
  lda #$3F
  ldy #$05
  jsr vpush
  lda ptr
  clc
  adc #2
  sta ptr
  bcc :+
  inc ptr+1
: lda #$3F                 ; the crags light up with the sky
  ldy #$09
  jmp vpush
@one:
  lda #1
  sta tmp
  lda #$3F
  jmp vpush
@done:
  rts
candle:     .byte $37, $27
storm_sky:  .byte $04, $0F, $04, $13   ; dark: sky 1-2, crags 1-2
            .byte $14, $30, $14, $23   ; lit

load_stage:                ; the stage belongs to the second fighter (the challenger's opponent)
  lda pchar+1
  asl
  tax
  lda stage_tbl,x
  sta ptr
  lda stage_tbl+1,x
  sta ptr+1
  lda #%10010000
  sta ppuctrl_v
  jsr load_nametable
  jmp load_palettes

st_select:
  lda padnew
  and #BTN_B
  beq :+
  jsr goto_title
  jmp after_state
: ldx #0
  lda padnew
  jsr pick_lr
  lda mode
  cmp #1
  bne @solo
  ldx #1
  lda padnew+1
  jsr pick_lr
  ldx #1
: lda padnew,x
  and #BTN_UP|BTN_DOWN
  beq :+
  lda pchar,x
  eor #2
  sta pchar,x
  stx tmp+3
  lda #2
  jsr sfx
  ldx tmp+3
: dex
  bpl :--
  jmp @lvl
@solo:
  ldx #1
  lda padnew
  and #BTN_UP
  beq :+
  lda #BTN_RIGHT
  jsr pick_lr
: lda padnew
  and #BTN_DOWN
  beq @lvl
  lda #BTN_LEFT
  jsr pick_lr
@lvl:
  lda padnew
  and #BTN_SEL
  beq :++
  inc level
  lda level
  cmp #3
  bcc :+
  lda #0
  sta level
: lda #2
  jsr sfx
: lda padnew
  ora padnew+1
  and #BTN_START|BTN_A
  beq :+
  jsr new_match
  jmp after_state
: lda mode                ; difficulty / hint line under the portraits
  cmp #1
  beq @start
  lda frame
  and #64
  bne @start
  lda #MSG_LEVEL
  clc
  adc level
  tax
  bne @msg
@start:
  ldx #MSG_CHOOSE
@msg:
  jsr queue_msg
  lda #$23                 ; move the message to row 25
  sta vbuf
  lda #$28
  sta vbuf+1
  jmp after_state

draw_select:
  jsr oam_clear
  ; sprite 0: hidden behind the divider, times the CHR table switch
  lda #87
  sta $0200
  lda #1
  sta $0201
  lda #$20
  sta $0202
  lda #124
  sta $0203
  lda #4
  sta oam_i
  lda #0
  sta m_face
  sta m_pal
  ldx #1
@player:
  stx tmp+3
  ldy pchar,x
  lda cur_x,y
  sta m_ox
  lda cur_y,y
  sec
  sbc #1
  sta m_oy
  stx m_pal
  ; player number above the portrait: 1P left, 2P right
  lda #248
  sta m_dy
  lda #0
  cpx #0
  beq :+
  lda #48
: sta m_dx
  lda #DIGIT1
  cpx #0
  beq :+
  lda #DIGIT2
: sta m_tile
  lda #0
  sta m_attr
  jsr emit
  ; four corners, pulsing; the players alternate so both show on the same portrait
  txa
  asl
  asl
  asl
  asl
  eor frame
  and #16
  beq @next
  ldy #3
@corner:
  sty tmp+1
  lda corner_dx,y
  sta m_dx
  lda corner_dy,y
  sta m_dy
  lda corner_attr,y
  sta m_attr
  lda #CORNER
  sta m_tile
  jsr emit
  ldy tmp+1
  dey
  bpl @corner
@next:
  ldx tmp+3
  dex
  bpl @player
  rts
corner_dx:   .byte 254, 50, 254, 50
corner_dy:   .byte 254, 254, 50, 50
corner_attr: .byte $00, $40, $80, $C0

pick_lr:                   ; A = pad bits, X = fighter
  and #BTN_LEFT|BTN_RIGHT
  beq @no
  and #BTN_LEFT
  beq :+
  dec pchar,x
  jmp :++
: inc pchar,x
: lda pchar,x
  and #3
  sta pchar,x
  stx tmp+3
  lda #2
  jsr sfx
  ldx tmp+3
@no:
  rts

queue_names:
  ldx #1
: stx tmp+3
  lda pchar,x
  asl
  asl
  asl
  clc
  adc #<names
  sta ptr
  lda #>names
  adc #0
  sta ptr+1
  lda #8
  sta tmp
  ldy #$42
  cpx #0
  beq :+
  ldy #$56
: lda #$20
  jsr vpush
  ldx tmp+3
  dex
  bpl :--
  rts

queue_msg:                 ; X = message id, shown on row 8
  lda #0
  sta ptr+1
  txa
  asl
  asl
  asl
  asl
  rol ptr+1
  clc
  adc #<messages
  sta ptr
  lda ptr+1
  adc #>messages
  sta ptr+1
queue_row8:
  lda #16
  sta tmp
  lda #$21
  ldy #$08
  jmp vpush
queue_clear_msg:
  lda pchar+1
  asl
  tax
  lda stage_tbl,x
  clc
  adc #<(8*32+8)
  sta ptr
  lda stage_tbl+1,x
  adc #>(8*32+8)
  sta ptr+1
  jmp queue_row8

; ------------------------------------------------------------ match / round setup
new_match:
  lda #0
  sta pwins
  sta pwins+1
  sta round
new_round:
  jsr screen_off
  lda #99
  sta clock
  jsr reset_fighters
  jsr load_stage
  ; names are written while rendering is off
  lda #0
  sta vlen
  jsr queue_names
  jsr queue_hud
  jsr flush_now
  lda #G_INTRO
  sta gstate
  lda #110
  sta gtimer
  lda #99
  sta clock
  lda #0
  sta clock_sub
  lda #2
  jsr music_start
  jmp screen_on
flush_now:
  ldx #0
@blk:
  lda vbuf,x
  beq @done
  bit $2002
  sta $2006
  lda vbuf+1,x
  sta $2006
  ldy vbuf+2,x
  inx
  inx
  inx
: lda vbuf,x
  sta $2007
  inx
  dey
  bne :-
  beq @blk
@done:
  lda #0
  sta vbuf
  sta vlen
  rts

reset_fighters:
  ldx #1
: lda #MAXHP
  sta hp,x
  lda #0
  sta prage,x
  sta ph,x
  sta pstate,x
  sta ptimer,x
  sta ppose,x
  sta phit,x
  sta pinv,x
  sta tap_t,x
  sta down_t,x
  sta ai_t,x
  sta ai_pad,x
  sta jact,x
  sta pcrouch,x
  sta phold,x
  sta pnew,x
  sta pvx,x
  lda #$FF
  sta ai_cmd,x
  txa
  sta pface,x
  dex
  bpl :-
  lda #72
  sta px
  lda #184
  sta px+1
  lda #0
  sta hitstop
  sta paused
  ldx #2
: sta fx_t,x
  dex
  bpl :-
  rts

st_intro:
  dec gtimer
  lda gtimer
  cmp #50
  bcc @fight
  bne :+
  lda #3
  jsr sfx
  jsr queue_clear_msg
  jmp @hud
: cmp #105
  bne @hud
  lda #MSG_ROUND
  clc
  adc round
  tax
  jsr queue_msg
  jmp @hud
@fight:
  cmp #49
  bne :+
  ldx #MSG_FIGHT
  jsr queue_msg
  jmp @hud
: cmp #10
  bne @hud
  jsr queue_clear_msg
  lda #G_FIGHT
  sta gstate
@hud:
  jsr update_poses
  jsr demo_exit
  jmp after_state

demo_exit:
  lda demo
  beq :+
  lda padnew
  and #BTN_START|BTN_A
  beq :+
  jsr goto_title
: rts

; ------------------------------------------------------------ fight
st_fight:
  jsr demo_exit
  lda gstate
  cmp #G_FIGHT
  jne after_state
  lda padnew
  ora padnew+1
  and #BTN_START
  beq @nopause
  lda demo
  bne @nopause
  lda paused
  eor #1
  sta paused
  lda #2
  jsr sfx
  lda paused
  beq :+
  ldx #MSG_PAUSE
  jsr queue_msg
  jmp after_state
: jsr queue_clear_msg
@nopause:
  lda paused
  beq :++
  lda padnew
  and #BTN_SEL
  beq :+
  jsr goto_title
: jmp after_state
: jsr gather_input
  jsr step_world
  ; round clock
  inc clock_sub
  lda clock_sub
  cmp #60
  bcc :+
  lda #0
  sta clock_sub
  dec clock
: jsr queue_hud
  lda hp
  beq @ko
  lda hp+1
  beq @ko
  lda clock
  bne @go
  ldx #MSG_TIME
  bne @end
@ko:
  ldx #MSG_KO
  lda #20
  sta shake
@end:
  lda #0
  sta vlen
  txa                      ; queue_hud uses tmp+3, so keep the message id on the stack
  pha
  jsr queue_hud
  pla
  tax
  jsr queue_msg
  lda #G_KO
  sta gstate
  lda #210
  sta gtimer
  jsr music_stop
@go:
  jmp after_state

gather_input:
  ldx #1
@each:
  txa
  eor #1
  sta o
  lda mode
  beq @m0
  cmp #1
  beq @human
  bne @cpu
@m0:
  cpx #0
  beq @human
@cpu:
  jsr ai_think             ; returns pad byte in A
  jmp @set
@human:
  lda #$FF
  sta ai_cmd,x
  lda pad,x
@set:
  tay
  eor phold,x
  sty phold,x
  and phold,x
  ora pnew,x               ; presses during hit-stop stay buffered
  sta pnew,x
  dex
  bpl @each
  rts

step_world:
  lda hitstop
  beq :+
  dec hitstop
  jmp step_fx
: ldx #1
: txa
  eor #1
  sta o
  jsr step_fighter
  ldx o
  txa
  eor #1
  tax
  dex
  bpl :-
  jsr push_apart
  jsr resolve_hits
  jsr step_projectiles
  jsr step_fx
  jmp update_poses

; X = fighter, o = other
step_fighter:
  lda pinv,x
  beq :+
  dec pinv,x
: lda tap_t,x
  beq :+
  dec tap_t,x
: lda down_t,x
  beq :+
  dec down_t,x
: lda phold,x
  and #BTN_DOWN
  beq :+
  lda #18
  sta down_t,x
: lda pstate,x
  asl
  tay
  lda fstates+1,y
  pha
  lda fstates,y
  pha
  php
  rti
fstates:
  .word fs_free, fs_jump, fs_attack, fs_stun, fs_stun, fs_down, fs_dash, fs_fall, fs_none, fs_none
fs_none:
  jmp fs_end

face_other:
  ldy o
  lda #0
  sta pface,x
  lda px,y
  cmp px,x
  bcs :+
  lda #1
  sta pface,x
: rts

; tmp = forward bit, tmp+1 = back bit
dirs:
  lda #BTN_RIGHT
  ldy pface,x
  beq :+
  lda #BTN_LEFT
: sta tmp
  eor #3
  sta tmp+1
  rts

fs_free:
  jsr face_other
  jsr dirs
  lda #0
  sta pcrouch,x
  lda phold,x
  and #BTN_DOWN
  beq :+
  inc pcrouch,x
: jsr try_attack
  bcc :+
  jmp fs_end
: lda phold,x
  and #BTN_UP
  beq @nojump
  lda #ST_JUMP
  sta pstate,x
  lda #0
  sta ptimer,x
  sta jused,x
  sta pvx,x
  lda phold,x
  and #BTN_RIGHT
  beq :+
  lda #2
  sta pvx,x
: lda phold,x
  and #BTN_LEFT
  beq :+
  lda #$FE
  sta pvx,x
: jmp fs_end
@nojump:
  lda pcrouch,x
  jne fs_end
  ; double tap = dash / back step
  lda pnew,x
  and #BTN_LEFT|BTN_RIGHT
  beq @walk
  cmp tap_dir,x
  bne @first
  ldy tap_t,x
  beq @first
  sta tap_dir,x
  lda #ST_DASH
  sta pstate,x
  lda #10
  sta ptimer,x
  lda tap_dir,x
  and tmp+1
  beq :+
  lda #8
  sta pinv,x
: lda #1
  jsr sfx_keep_x
  jmp fs_end
@first:
  sta tap_dir,x
  lda #12
  sta tap_t,x
@walk:
  lda phold,x
  and #BTN_LEFT|BTN_RIGHT
  jeq fs_end
  ldy pchar,x
  lda char_speed,y
  clc
  adc psub,x
  pha
  and #3
  sta psub,x
  pla
  lsr
  lsr
  sta tmp+2
  lda phold,x
  and #BTN_RIGHT
  beq :+
  lda px,x
  clc
  adc tmp+2
  sta px,x
  jmp fs_end
: lda px,x
  sec
  sbc tmp+2
  sta px,x
  jmp fs_end

fs_jump:
  inc ptimer,x
  lda ptimer,x
  cmp #JUMPLEN
  bcc :+
  lda #ST_FREE
  sta pstate,x
  lda #0
  sta ph,x
  jmp fs_end
: tay
  lda jump_arc,y
  sta ph,x
  lda px,x
  clc
  adc pvx,x
  sta px,x
  lda pnew,x
  and #BTN_A|BTN_B
  jeq fs_end
  lda jused,x
  jne fs_end
  lda #M_AIR
  jsr start_move
  jmp fs_end

fs_attack:
  ; A+B can cancel the first frames of a normal into the super
  lda ptimer,x
  cmp #4
  bcs :+
  lda pmove,x
  cmp #M_AIR
  bcs :+
  jsr try_super
  jcs fs_end
: inc ptimer,x
  ldy pmove,x
  cpy #M_AIR
  bne @ground
  inc jused,x
  ; keep flying while slashing
  lda jused,x
  clc
  adc ptimer,x
  lda ph,x
  beq @land
  lda px,x
  clc
  adc pvx,x
  sta px,x
  lda ph,x
  sec
  sbc #3
  bcs :+
@land:
  lda #0
  sta ph,x
  lda #ST_FREE
  sta pstate,x
  jmp fs_end
: sta ph,x
  jmp fs_end
@ground:
  lda ptimer,x
  cmp mv_start,y
  bne :+
  cpy #M_WAVE
  bne @swing
  jsr fire
  jmp :+
@swing:
  lda #1
  jsr sfx_keep_x
  ldy pmove,x
: lda mv_lunge,y
  beq @noLunge
  sta tmp+2
  lda mv_start,y
  clc
  adc mv_active,y
  cmp ptimer,x
  bcc @noLunge
  ; stop when already touching the opponent
  ldy o
  lda px,x
  sec
  sbc px,y
  bcs :+
  eor #$FF
  adc #1
: cmp #26
  bcc @noLunge
  lda pface,x
  bne :+
  lda px,x
  clc
  adc tmp+2
  sta px,x
  jmp @noLunge
: lda px,x
  sec
  sbc tmp+2
  sta px,x
@noLunge:
  ldy pmove,x
  lda mv_start,y
  clc
  adc mv_active,y
  adc mv_recover,y
  cmp ptimer,x
  jcs fs_end
  lda #ST_FREE
  sta pstate,x
  jmp fs_end

fs_stun:                   ; hit / block stun with decaying knockback
  lda px,x
  clc
  adc pvx,x
  sta px,x
  lda frame
  and #3
  bne :++
  lda pvx,x
  beq :++
  bmi :+
  dec pvx,x
  jmp :++
: inc pvx,x
: dec ptimer,x
  jne fs_end
  lda #ST_FREE
  sta pstate,x
  jmp fs_end

fs_down:
  lda #0
  sta ph,x
  lda hp,x
  beq @dead
  dec ptimer,x
  bne fs_end
  lda #ST_FREE
  sta pstate,x
  lda #24
  sta pinv,x
  jmp fs_end
@dead:
  lda #ST_DEAD
  sta pstate,x
  jmp fs_end

fs_dash:
  lda tap_dir,x
  and #BTN_RIGHT
  beq :+
  lda px,x
  clc
  adc #4
  sta px,x
  jmp :++
: lda px,x
  sec
  sbc #4
  sta px,x
: jsr try_attack            ; dash can be cancelled into an attack
  bcs fs_end
  dec ptimer,x
  bne fs_end
  lda #ST_FREE
  sta pstate,x
  jmp fs_end

fs_fall:
  lda px,x
  clc
  adc pvx,x
  sta px,x
  inc ptimer,x
  lda ptimer,x
  cmp #16
  bcs :+
  lda ph,x
  adc #2
  sta ph,x
  jmp fs_end
: lda ph,x
  sec
  sbc #4
  bcc :+
  sta ph,x
  jmp fs_end
: lda #0
  sta ph,x
  lda #ST_DOWN
  sta pstate,x
  lda #40
  sta ptimer,x
  lda #6
  sta shake
  lda #5
  jsr add_dust

fs_end:
  lda px,x
  cmp #MINX
  bcs :+
  lda #MINX
  sta px,x
: cmp #MAXX
  bcc :+
  lda #MAXX
  sta px,x
: lda #0
  sta pnew,x
  rts

; start move A for fighter X
start_move:
  sta pmove,x
  lda #ST_ATTACK
  sta pstate,x
  lda #0
  sta ptimer,x
  sta phit,x
  rts

try_super:                 ; C set if started
  lda prage,x
  cmp #MAXRAGE
  bcc @no
  lda ai_cmd,x
  cmp #M_SUPER
  beq @yes
  lda phold,x
  and #BTN_A|BTN_B
  cmp #BTN_A|BTN_B
  bne @no
@yes:
  lda #0
  sta prage,x
  lda #$FF
  sta ai_cmd,x
  lda #M_SUPER
  jsr start_move
  lda #20
  sta pinv,x
  lda #14
  sta hitstop              ; dramatic freeze
  lda #3
  jsr sfx_keep_x
  sec
  rts
@no:
  clc
  rts

try_attack:                ; C set if a move started
  jsr try_super
  jcs @ret
  lda ai_cmd,x
  bmi @human
  ldy #$FF
  sty ai_cmd,x
  cmp #M_SUPER
  jeq @none
  cmp #M_WAVE
  bne :+
  ldy jact,x
  bne @none
: jmp @go
@human:
  jsr dirs
  lda pnew,x
  and #BTN_A
  beq @b
  lda down_t,x
  beq @normalA
  lda phold,x
  and tmp
  beq @normalA
  lda jact,x
  bne @normalA
  lda #M_WAVE
  bne @go
@normalA:
  lda phold,x
  and #BTN_DOWN
  beq :+
  lda #M_LOW
  bne @go
: lda phold,x
  and tmp
  beq :+
  lda #M_HEAVY
  bne @go
: lda #M_LIGHT
  beq @go
@b:
  lda pnew,x
  and #BTN_B
  beq @none
  lda down_t,x
  beq @normalB
  lda phold,x
  and tmp+1
  beq @normalB
  lda #M_RUSH
  bne @go
@normalB:
  lda phold,x
  and #BTN_DOWN
  beq :+
  lda #M_SWEEP
  bne @go
: lda phold,x
  and tmp
  beq :+
  ldy o
  lda px,x
  sec
  sbc px,y
  bcs @abs
  eor #$FF
  adc #1
@abs:
  cmp #28
  bcs :+
  lda #M_THROW
  bne @go
: lda #M_THRUST
@go:
  jsr start_move
  cmp #M_SUPER
  sec
@ret:
  rts
@none:
  clc
  rts

fire:
  lda #1
  sta jact,x
  lda pface,x
  sta jdir,x
  bne :+
  lda px,x
  clc
  adc #18
  bcc :++
  lda #250
  bne :++
: lda px,x
  sec
  sbc #18
: sta jx,x
  lda #3
  jmp sfx_keep_x

push_apart:
  lda ph
  cmp #30
  bcs @no
  lda ph+1
  cmp #30
  bcs @no
  lda pstate
  cmp #ST_DOWN
  beq @no
  lda pstate+1
  cmp #ST_DOWN
  beq @no
  lda px
  cmp px+1
  bcs @p0_right
  lda px+1
  sec
  sbc px
  cmp #26
  bcs @no
  lda px
  cmp #MINX+2
  bcc :+
  dec px
  dec px
: lda px+1
  cmp #MAXX-1
  bcs @no
  inc px+1
  inc px+1
@no:
  rts
@p0_right:
  lda px
  sec
  sbc px+1
  cmp #26
  bcs @no
  lda px+1
  cmp #MINX+2
  bcc :+
  dec px+1
  dec px+1
: lda px
  cmp #MAXX-1
  bcs @no
  inc px
  inc px
  rts

; is fighter X in the active window?  C set = yes
is_active:
  lda pstate,x
  cmp #ST_ATTACK
  bne @no
  ldy pmove,x
  lda ptimer,x
  cmp mv_start,y
  bcc @no
  lda mv_start,y
  clc
  adc mv_active,y
  cmp ptimer,x
  beq @no
  bcc @no
  sec
  rts
@no:
  clc
  rts

dist:                      ; A = |px0 - px1|
  lda px
  sec
  sbc px+1
  bcs :+
  eor #$FF
  adc #1
: rts

; res: 0 miss, 1 hit, 2 blocked
check_hit:
  lda #0
  sta res,x
  jsr is_active
  bcc @ret
  lda phit,x
  bne @ret
  ldy pmove,x
  lda mv_flags,y
  sta tmp+2
  and #F_PROJ
  bne @ret
  ldy o
  lda pinv,y
  bne @ret
  lda pstate,y
  cmp #ST_DOWN
  bcs :+
  bcc @alive
: cmp #ST_DASH
  bne @ret
@alive:
  ; in front of the attacker?
  lda pface,x
  bne @left
  lda px,y
  clc
  adc #10
  cmp px,x
  bcc @ret
  bcs @range
@left:
  lda px,x
  clc
  adc #10
  cmp px,y
  bcc @ret
@range:
  ldy pchar,x
  lda char_reach,y
  ldy pmove,x
  clc
  adc mv_reach,y
  sta tmp
  jsr dist
  cmp tmp
  beq :+
  bcs @ret
: ldy o
  lda tmp+2
  and #F_AIR
  beq @gnd
  lda ph,x
  sec
  sbc ph,y
  bcc @defend
  cmp #40
  bcc @defend
@ret:
  rts
@gnd:
  lda ph,y
  cmp #28
  bcs @ret
  lda tmp+2
  and #F_LOW
  beq :+
  lda ph,y
  cmp #6
  bcs @ret
: lda tmp+2
  and #F_HIGH
  beq :+
  lda pcrouch,y
  beq :+
  lda pstate,y
  beq @ret
: lda tmp+2
  and #F_THROW
  beq @defend
  lda pstate,y
  cmp #ST_HIT
  beq @ret
  cmp #ST_BLOCK
  beq @ret
  cmp #ST_JUMP
  beq @ret
  lda #1
  sta res,x
  rts
@defend:
  jsr can_block
  bcc @hit
  lda tmp+2
  and #F_LOW
  beq :+
  lda phold,y
  and #BTN_DOWN
  beq @hit
: lda tmp+2
  and #F_AIR
  beq :+
  lda phold,y
  and #BTN_DOWN
  bne @hit
: lda #2
  sta res,x
  rts
@hit:
  lda #1
  sta res,x
  rts

; Y = defender, attacker X.  C set if defender is holding away and able to guard
can_block:
  lda pstate,y
  beq :+
  cmp #ST_BLOCK
  bne @no
: lda #BTN_LEFT
  sta tmp+1
  lda px,y
  cmp px,x
  bcc :+
  lda #BTN_RIGHT
  sta tmp+1
: lda phold,y
  and tmp+1
  beq @no
  sec
  rts
@no:
  clc
  rts

resolve_hits:
  ; sword clash
  ldx #0
  jsr is_active
  bcc @noclash
  ldx #1
  jsr is_active
  bcc @noclash
  lda pmove
  cmp #M_SUPER
  bcs @noclash
  cmp #M_WAVE
  beq @noclash
  lda pmove+1
  cmp #M_SUPER
  bcs @noclash
  cmp #M_WAVE
  beq @noclash
  jsr dist
  cmp #52
  bcs @noclash
  ldx #1
: lda #ST_BLOCK
  sta pstate,x
  lda #18
  sta ptimer,x
  lda pface,x
  beq :+
  lda #3
  bne :++
: lda #$FD
: sta pvx,x
  lda #0
  sta ph,x
  dex
  bpl :---
  lda #12
  sta hitstop
  lda #8
  sta shake
  lda px
  clc
  adc px+1
  ror
  ldy #176
  ldx #1
  jsr add_fx
  jmp play_clang
@noclash:
  ldx #0
  lda #1
  sta o
  jsr check_hit
  ldx #1
  lda #0
  sta o
  jsr check_hit
  ldx #1
: txa
  eor #1
  sta o
  lda res,x
  beq :+
  jsr apply_hit
: dex
  bpl :--
  rts

apply_hit:                 ; attacker X, defender o, res,x
  inc phit,x
  ldy pmove,x
  lda mv_flags,y
  sta tmp+2
  ldy pchar,x
  lda mv_dmg_adj,y
  ldy pmove,x
  clc
  adc mv_dmg,y
  sta tmp+3                ; damage
  ; knockback away from the attacker
  ldy o
  lda #3
  sta tmp
  lda px,y
  cmp px,x
  bcs :+
  lda #$FD
  sta tmp
: lda res,x
  cmp #2
  bne damage
  lda #ST_BLOCK
  sta pstate,y
  lda #13
  sta ptimer,y
  lda tmp
  sta pvx,y
  lda #4
  sta hitstop
  lda tmp+2
  and #F_HEAVY
  beq :+
  lda hp,y
  cmp #3
  bcc :+
  sec
  sbc #2
  sta hp,y
: txa
  pha
  lda px,y
  ldy #180
  ldx #1
  jsr add_fx
  lda #4
  jsr sfx
  pla
  tax
  rts

; damage defender Y: tmp=knockback tmp+2=flags tmp+3=damage, attacker X
damage:
  lda hp,y
  sec
  sbc tmp+3
  bcs :+
  lda #0
: sta hp,y
  lda prage,y
  clc
  adc tmp+3
  cmp #MAXRAGE
  bcc :+
  lda #MAXRAGE
: sta prage,y
  lda prage,x
  clc
  adc #5
  cmp #MAXRAGE
  bcc :+
  lda #MAXRAGE
: sta prage,x
  lda tmp
  sta pvx,y
  lda #7
  sta hitstop
  lda #6
  sta shake
  lda tmp+2
  and #F_HEAVY
  beq :+
  lda #12
  sta hitstop
  lda #12
  sta shake
: lda hp,y
  beq @fall
  lda ph,y
  bne @fall
  lda tmp+2
  and #F_KD
  bne @fall
  lda #ST_HIT
  sta pstate,y
  lda #17
  sta ptimer,y
  lda tmp+2
  and #F_HEAVY
  beq @fx
  lda #24
  sta ptimer,y
  bne @fx
@fall:
  lda #ST_FALL
  sta pstate,y
  lda #0
  sta ptimer,y
@fx:
  txa
  pha
  lda #176
  sec
  sbc ph,y
  sta tmp
  lda px,y
  ldy tmp
  ldx #2
  jsr add_fx
  jsr play_thud
  pla
  tax
  rts

step_projectiles:
  ldx #1
@each:
  lda jact,x
  jeq @next
  ldy pchar,x
  lda char_pspd,y
  sta tmp
  lda jdir,x
  bne @left
  lda jx,x
  clc
  adc tmp
  jcs @kill
  cmp #248
  jcs @kill
  bcc @moved
@left:
  lda jx,x
  sec
  sbc tmp
  jcc @kill
  cmp #8
  jcc @kill
@moved:
  sta jx,x
  txa
  eor #1
  tay
  sty o
  sec
  sbc jx,y
  lda jact,y
  beq @body
  lda jx,x
  sec
  sbc jx,y
  bcs :+
  eor #$FF
  adc #1
: cmp #14
  bcs @body
  lda #0
  sta jact,y
  txa
  pha
  lda jx,x
  ldy #176
  ldx #1
  jsr add_fx
  jsr play_clang
  pla
  tax
  jmp @kill
@body:
  ldy o
  lda pinv,y
  bne @next
  lda ph,y
  cmp #30
  bcs @next
  lda pstate,y
  cmp #ST_DOWN
  beq @next
  cmp #ST_FALL
  bcs @next
  lda jx,x
  sec
  sbc px,y
  bcs :+
  eor #$FF
  adc #1
: cmp #14
  bcs @next
  lda #3
  sta tmp
  lda jdir,x
  beq :+
  lda #$FD
  sta tmp
: lda #F_HEAVY
  sta tmp+2
  ldy pchar,x
  lda mv_dmg_adj,y
  clc
  adc #11
  sta tmp+3
  ldy o
  jsr can_block
  bcc :+
  lda #2
  sta tmp+3
  lda #ST_BLOCK
  sta pstate,y
  lda #14
  sta ptimer,y
  lda hp,y
  cmp #3
  bcc @kill
  sbc #2
  sta hp,y
  lda #4
  jsr sfx_keep_x
  jmp @kill
: jsr damage
@kill:
  lda #0
  sta jact,x
@next:
  dex
  jpl @each
  rts

; effects: A = x, Y = y, X = type
add_fx:
  sta tmp
  stx tmp+1
  ldx #2
: lda fx_t,x
  beq :+
  dex
  bne :-
: lda tmp
  sta fx_x,x
  tya
  sta fx_y,x
  lda tmp+1
  sta fx_type,x
  lda #12
  sta fx_t,x
  rts
add_dust:                  ; A = type, at feet of fighter X
  stx tmp+3
  tay
  lda px,x
  sty tmp+2
  ldy #206
  ldx tmp+2
  jsr add_fx
  ldx tmp+3
  rts
step_fx:
  ldx #2
: lda fx_t,x
  beq :+
  dec fx_t,x
: dex
  bpl :--
  rts

play_thud:
  lda #0
  beq dmc_play
play_clang:
  lda #1
dmc_play:
  jmp dmc

sfx_keep_x:
  stx tmp+1
  jsr sfx
  ldx tmp+1
  rts

; ------------------------------------------------------------ pose selection
update_poses:
  ldx #1
@each:
  txa
  eor #1
  sta o
  ldy pstate,x
  cpy #ST_ATTACK
  bne :++
  ldy pmove,x
  lda ptimer,x
  cmp mv_start,y
  bcs :+
  lda mv_pose0,y
  jmp @set
: lda mv_start,y
  clc
  adc mv_active,y
  adc #4
  cmp ptimer,x
  lda mv_pose1,y
  bcs @set
  lda mv_pose2,y
  jmp @set
: cpy #ST_FREE
  bne @other
  lda pcrouch,x
  beq @stand
  ldy o
  jsr threatened
  bcc :+
  lda #10
  bne @set
: lda #3
  bne @set
@stand:
  lda phold,x
  and #BTN_LEFT|BTN_RIGHT
  beq @idle
  jsr threatened
  bcc :+
  lda #9
  bne @set
: lda frame
  lsr
  lsr
  lsr
  and #3
  tay
  lda walk_cycle,y
  jmp @set
@idle:
  lda frame
  and #32
  beq :+
  lda #16
  bne @set
: lda #0
  beq @set
@other:
  lda state_pose,y
  cpy #ST_BLOCK
  bne @set
  ldy pcrouch,x
  beq @set
  lda #10
@set:
  sta ppose,x
  dex
  jpl @each
  rts
walk_cycle: .byte 1,0,2,0
state_pose: .byte 0,4,0,11,9,12,14,11,13,12

threatened:                ; guard pose: holding back while the opponent attacks nearby
  ldy o
  lda pstate,y
  cmp #ST_ATTACK
  bne @no
  jsr dist
  cmp #70
  bcs @no
  ldy o
  txa
  tay
  stx tmp+2
  ldx o
  jsr can_block
  ldx tmp+2
  rts
@no:
  clc
  rts

; ------------------------------------------------------------ KO / match end
st_ko:
  dec gtimer
  lda gtimer
  cmp #120
  bcs :+
  jsr step_fx
:
  lda gtimer
  cmp #120
  beq @decide
  bcc @wait
  and #1                   ; slow motion
  bne @draw
  lda #0
  sta phold
  sta phold+1
  sta pnew
  sta pnew+1
  jsr step_world
@draw:
  jsr demo_exit
  jmp after_state
@decide:
  lda hp
  cmp hp+1
  beq @draw_round
  ldx #0
  bcs :+
  inx
: stx o
  inc pwins,x
  lda #ST_WIN
  sta pstate,x
  lda #0
  sta ph,x
  sta jact
  sta jact+1
  jsr update_poses
  lda #0
  sta vlen
  jsr queue_hud
  ldx #0
  lda pstate
  cmp #ST_WIN
  beq :+
  inx
: jsr make_win_msg          ; after the HUD: both use msgbuf
  lda #<msgbuf
  sta ptr
  lda #>msgbuf
  sta ptr+1
  jsr queue_row8
  lda #3
  jsr sfx
  jmp after_state
@draw_round:
  ldx #MSG_DRAW
  jsr queue_msg
  jmp after_state
@wait:
  lda ph
  ora ph+1
  beq :+
  jsr step_world
: lda gtimer
  bne @draw
  inc round
  lda pwins
  cmp #2
  bcs @match
  lda pwins+1
  cmp #2
  bcs @match
  lda round
  cmp #5                   ; repeated draws end the match
  bcs @match
  jsr new_round
  jmp after_state
@match:
  lda #G_MATCH
  sta gstate
  lda #240
  sta gtimer
  lda #1
  jsr music_start
  ldx #MSG_PRESS
  jsr queue_msg
  jmp after_state

make_win_msg:              ; "  NAME WINS     " for winner X
  ldy #15
  lda #0
: sta msgbuf,y
  dey
  bpl :-
  lda pchar,x
  asl
  asl
  asl
  tax
  ldy #0
: lda names,x
  beq :+
  sta msgbuf+2,y
  inx
  iny
  cpy #8
  bne :-
: iny
  ldx #0
: lda wins_txt,x
  sta msgbuf+2,y
  iny
  inx
  cpx #4
  bne :-
  rts
wins_txt: .byte "WINS"

st_match:
  lda gtimer
  beq :+
  dec gtimer
  cmp #180
  bcs @done
: lda demo
  beq :+
  lda gtimer
  bne @done
  jsr goto_title
  jmp after_state
: lda padnew
  ora padnew+1
  and #BTN_START|BTN_A
  beq :+
  jsr goto_select
  jmp after_state
: lda padnew
  and #BTN_SEL
  bne @title
  lda mode
  cmp #2
  bne @done
  lda gtimer
  bne @done
  jsr new_match            ; CPU vs CPU keeps fighting
  jmp after_state
@title:
  jsr goto_title
@done:
  jmp after_state

; ------------------------------------------------------------ HUD
queue_hud:
  ldx #1
@each:
  stx tmp+3
  ; health bar, 12 tiles
  lda hp,x
  ldy #12
  jsr make_bar
  ldy #$62
  cpx #0
  beq :+
  ldy #$72
: lda #$20
  jsr vpush
  ; rage bar + round marks
  ldx tmp+3
  lda prage,x
  ldy #8
  jsr make_bar
  ldy #7
: ldx #8
: lda msgbuf,y
  cmp bar_tiles,x
  beq :+
  dex
  bpl :-
: lda rbar_tiles,x
  sta msgbuf,y
  dey
  bpl :---
  ldx tmp+3
  ldy #$82
  cpx #0
  beq :+
  ldy #$96
: lda #$20
  jsr vpush
  ldx tmp+3
  lda #0
  sta msgbuf
  sta msgbuf+1
  lda pwins,x
  beq :++
  cmp #2
  bcc :+
  lda #WINMARK
  sta msgbuf+1
: lda #WINMARK
  sta msgbuf
: lda #2
  sta tmp
  ldy #$8B
  cpx #0
  beq :+
  ldy #$93
: lda #$20
  jsr vpush
  ldx tmp+3
  ; blinking cloth when the rage gauge is full
  jsr cloth
  ldy prage,x
  cpy #MAXRAGE
  bcc :+
  pha
  lda frame
  and #8
  tay
  pla
  cpy #0
  beq :+
  lda #$26
: sta msgbuf
  lda #1
  sta tmp
  lda tmp+3
  asl
  asl
  clc
  adc #$12
  tay
  lda #$3F
  jsr vpush
  ldx tmp+3
  dex
  jpl @each
  ; timer
  lda clock
  ldx #0
: cmp #10
  bcc :+
  sbc #10
  inx
  bne :-
: clc
  adc #'0'
  sta msgbuf+1
  txa
  clc
  adc #'0'
  sta msgbuf
  lda #<msgbuf
  sta ptr
  lda #>msgbuf
  sta ptr+1
  lda #2
  sta tmp
  lda #$20
  ldy #$6F
  jmp vpush

make_bar:                  ; A = value (8 per tile), Y = tiles; fills msgbuf and sets ptr/tmp
  sty tmp
  sta tmp+1
  ldy #0
: lda tmp+1
  cmp #8
  bcc :+
  sbc #8
  sta tmp+1
  lda #8
  bne :++
: ldx #0
  stx tmp+1
: tax
  lda bar_tiles,x
  sta msgbuf,y
  iny
  cpy tmp
  bne :---
  ldx tmp+3
  lda #<msgbuf
  sta ptr
  lda #>msgbuf
  sta ptr+1
  rts

; ------------------------------------------------------------ sprites
oam_clear:
  lda #$F8
  ldx #0
: sta $0200,x
  inx
  inx
  inx
  inx
  bne :-
  stx oam_i
  rts

emit:                      ; one sprite from m_dx/m_dy/m_tile/m_attr, mirrored by m_face
  ldx oam_i
  cpx #252
  bcs @skip
  lda m_attr
  ora m_pal
  ldy m_face
  beq :+
  eor #$40
  pha
  lda m_dx
  eor #$FF                 ; -dx-8
  sec
  sbc #7
  sta m_dx
  pla
: sta $0202,x
  lda m_dx
  bmi @neg
  clc
  adc m_ox
  bcs @skip
  bcc @x
@neg:
  clc
  adc m_ox
  bcc @skip
@x:
  sta $0203,x
  lda m_oy
  clc
  adc m_dy
  sta $0200,x
  lda m_tile
  sta $0201,x
  txa
  clc
  adc #4
  sta oam_i
@skip:
  rts

draw_meta:                 ; (ptr) -> y,tile,attr,x ... $80
  ldy #0
: lda (ptr),y
  cmp #$80
  beq :+
  sta m_dy
  iny
  lda (ptr),y
  sta m_tile
  iny
  lda (ptr),y
  sta m_attr
  iny
  lda (ptr),y
  sta m_dx
  iny
  sty tmp+2
  jsr emit
  ldy tmp+2
  bne :-
: rts

draw_fx_meta:              ; X = effect id
  txa
  asl
  tax
  lda fx_tbl,x
  sta ptr
  lda fx_tbl+1,x
  sta ptr+1
  jmp draw_meta

draw_fighter:              ; X = fighter
  stx tmp+3
  lda px,x
  sta m_ox
  lda #FLOOR
  sec
  sbc ph,x
  sta m_oy
  lda pface,x
  sta m_face
  stx m_pal
  ; back-step invulnerability / wake-up blink
  lda pinv,x
  beq :+
  lda frame
  and #2
  bne :+
  rts
: ; head (4 tiles)
  ldy ppose,x
  lda head_y,y
  cmp #$80
  beq @nohead
  lda pchar,x
  asl
  asl
  sta tmp
  ldx #0
@head:
  ldy tmp+3
  lda ppose,y
  tay
  txa
  and #1
  asl
  asl
  asl
  clc
  adc head_x,y
  sta m_dx
  txa
  and #2
  asl
  asl
  clc
  adc head_y,y
  sta m_dy
  txa
  clc
  adc tmp
  tay
  lda head_tile,y
  sta m_tile
  lda head_attr,y
  sta m_attr
  stx tmp+1
  jsr emit
  ldx tmp+1
  inx
  cpx #4
  bne @head
@nohead:
  ldx tmp+3
  lda ppose,x
  asl
  tay
  lda body_tbl,y
  sta ptr
  lda body_tbl+1,y
  sta ptr+1
  jsr draw_meta
  ldx tmp+3
  lda pchar,x              ; weapon table index = char*17 + pose
  asl
  asl
  asl
  asl
  clc
  adc pchar,x
  adc ppose,x
  asl
  tay
  lda weap_tbl,y
  sta ptr
  lda weap_tbl+1,y
  bcc :+
  lda weap_tbl+257,y
: sta ptr+1
  lda #0
  sta m_pal
  jsr draw_meta
  ldx tmp+3
  rts

draw_all:
  jsr oam_clear
  ; effects first so they sit in front
  ldx #2
@fx:
  lda fx_t,x
  beq @nf
  lda fx_x,x
  sta m_ox
  lda fx_y,x
  sta m_oy
  lda #0
  sta m_pal
  lda frame
  lsr
  lsr
  and #1
  sta m_face
  stx tmp+3
  lda fx_type,x
  tax
  jsr draw_fx_meta
  ldx tmp+3
@nf:
  dex
  bpl @fx
  ldx #1
@arc:
  jsr is_active            ; slash trail
  bcc @pj
  ldy pmove,x
  cpy #M_WAVE
  beq @pj
  cpy #M_THROW
  beq @pj
  lda px,x
  sta m_ox
  lda #FLOOR-26
  sec
  sbc ph,x
  cpy #M_LOW
  bcc :+
  cpy #M_AIR
  bcs :+
  adc #15
: sta m_oy
  lda pface,x
  sta m_face
  lda m_ox
  ldy m_face
  bne :+
  clc
  adc #20
  bcc :++
  lda #255
  bne :++
: sec
  sbc #20
  bcs :+
  lda #0
: sta m_ox
  lda #0
  sta m_pal
  stx tmp+3
  ldx #0
  jsr draw_fx_meta
  ldx tmp+3
@pj:
  lda jact,x
  beq @na
  lda jx,x
  sta m_ox
  lda #FLOOR-28
  sta m_oy
  lda jdir,x
  sta m_face
  lda #0
  sta m_pal
  stx tmp+3
  ldy pchar,x
  ldx char_pgfx,y
  jsr draw_fx_meta
  ldx tmp+3
@na:
  dex
  bpl @arc
  ; alternate who has sprite priority so overflow flickers instead of vanishing
  lda frame
  and #1
  tax
  jsr draw_fighter
  lda tmp+3
  eor #1
  tax
  jmp draw_fighter

; ------------------------------------------------------------ tables
;            light heavy thrust low sweep air wave rush super throw
mv_start:   .byte 5, 14,  8,  7, 10,  4, 14, 11, 12,  5
mv_active:  .byte 3,  4,  4,  4,  4, 14,  2, 10, 20,  3
mv_recover: .byte 9, 19, 12, 12, 20,  4, 22, 18, 24, 20
mv_dmg:     .byte 8, 17,  7,  8,  9, 11,  0, 15, 34, 15
mv_reach:   .byte 38,44, 46, 40, 40, 36,  0, 34, 40, 27
mv_flags:   .byte F_HIGH, F_HEAVY, 0, F_LOW, F_LOW|F_KD, F_AIR, F_PROJ, F_HEAVY|F_KD, F_HEAVY|F_KD, F_THROW|F_KD|F_HEAVY
mv_lunge:   .byte 0,  1,  1,  0,  0,  0,  0,  5,  6,  0
mv_pose0:   .byte 0,  5,  0,  3,  3, 15,  5,  5,  5, 14
mv_pose1:   .byte 6,  6, 14,  8,  8, 15,  6, 14,  6, 14
mv_pose2:   .byte 0,  8,  0,  3,  3,  4,  6,  6,  8,  0

; characters:     HAYATO SHIZUKA KAGE GOUKI
char_color:  .byte $12, $16, $1A, $00
char_speed:  .byte 6, 5, 8, 4                 ; quarter pixels per frame
char_reach:  .byte 0, 4, 2, 2               ; signed
mv_dmg_adj:  .byte 0, $FF, 0, $FF             ; signed
char_pspd:   .byte 4, 3, 6, 2
char_pgfx:   .byte 3, 4, 4, 3
names:
  .byte "HAYATO",0,0, "SHIZUKA",0, "KAGE",0,0,0,0, "GOUKI",0,0,0

MSG_CHOOSE=0
MSG_LEVEL=1
MSG_ROUND=4
MSG_FIGHT=9
MSG_KO=10
MSG_TIME=11
MSG_DRAW=12
MSG_PAUSE=13
MSG_PRESS=14
messages:
  .byte "  CHOOSE  START "
  .byte " SELECT - EASY  "
  .byte " SELECT - NORMAL"
  .byte " SELECT - HARD  "
  .byte "     ROUND 1    "
  .byte "     ROUND 2    "
  .byte "     ROUND 3    "
  .byte "     ROUND 4    "
  .byte "     ROUND 5    "
  .byte "     FIGHT !    "
  .byte "     K.O. !     "
  .byte "     TIME UP    "
  .byte "      DRAW      "
  .byte "      PAUSE     "
  .byte "  PRESS START   "

.include "ai.s"
.include "sound.s"
.include "data.inc"

.segment "VECTORS"
  .word nmi, reset, irq
