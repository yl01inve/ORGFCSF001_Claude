; Copyright (C) 2026 YuLiangSun
; SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
; CPU opponent. Produces a virtual pad plus (for specials) a move request, under the same rules as a player.
.segment "CODE"
ai_think:                  ; X = self, o = other -> A = pad
  lda ai_t,x
  beq @decide
  dec ai_t,x
  lda ai_pad,x
  rts
@decide:
  lda #$FF
  sta ai_cmd,x
  ldy level
  jsr rand_x
  and ai_jitter,y
  clc
  adc ai_delay,y
  sta ai_t,x
  ldy o
  lda #BTN_RIGHT
  sta tmp                  ; toward
  lda px,y
  cmp px,x
  bcs :+
  lda #BTN_LEFT
  sta tmp
: lda tmp
  eor #3
  sta tmp+1                ; away
  lda px,x
  sec
  sbc px,y
  bcs :+
  eor #$FF
  adc #1
: sta tmp+2                ; distance
  ldy pchar,x               ; spacing is judged relative to own blade length
  sec
  sbc char_reach,y
  sta tmp+2
  ldy o
  ; 1. incoming projectile
  lda jact,y
  beq @no_proj
  lda jx,y
  sec
  sbc px,x
  bcs :+
  eor #$FF
  adc #1
: cmp #90
  bcs @no_proj
  jsr rand_x
  ldy level
  cmp ai_guard,y
  jcs @walk_in
  cmp #70
  bcc :+
  lda #BTN_UP
  ora tmp
  jmp @keep
: lda tmp+1
  jmp @keep
@no_proj:
  ; 2. defend against an attack
  ldy o
  lda pstate,y
  cmp #ST_ATTACK
  bne @offence
  lda tmp+2
  cmp #60
  bcs @offence
  jsr rand_x
  ldy level
  cmp ai_guard,y
  bcs @offence
  ldy o
  lda pmove,y
  cmp #M_THROW
  bne :+
  lda #BTN_UP
  jmp @keep
: tay
  lda mv_flags,y
  and #F_LOW
  beq :+
  lda #BTN_DOWN
: ora tmp+1
  jmp @keep
@offence:
  lda prage,x
  cmp #MAXRAGE
  bcc :+
  lda tmp+2
  cmp #90
  bcs :+
  lda #M_SUPER
  sta ai_cmd,x
  lda #0
  jmp @keep
: ; 3. punish a helpless opponent
  ldy o
  lda pstate,y
  cmp #ST_DOWN
  bne :+
  lda tmp+2
  cmp #48
  bcc @retreat
  bcs @walk_in
: lda tmp+2
  cmp #100
  bcs @far
  cmp #50
  bcs @mid
  ; close range
  jsr rand_x
  and #15
  tay
  lda tmp+2
  cmp #26
  bcs :+
  cpy #4
  bcs :+
  lda #M_THROW
  sta ai_cmd,x
  bne @idle
: lda close_tbl,y
  bmi @retreat
  sta ai_cmd,x
@idle:
  lda #0
  jmp @keep
@mid:
  jsr rand_x
  and #15
  cmp #6
  bcc @walk_in
  cmp #8
  bcs :+
  lda #M_THRUST
  sta ai_cmd,x
  bne @idle
: cmp #10
  bcs :+
  lda #M_RUSH
  sta ai_cmd,x
  bne @idle
: cmp #12
  bcs :+
  lda #BTN_UP
  ora tmp
  bne @keep
: cmp #14
  bcc @idle
@retreat:
  lda tmp+1
  bne @keep
@far:
  jsr rand_x
  and #15
  cmp #5
  bcs @walk_in
  lda #M_WAVE
  sta ai_cmd,x
  bne @idle
@walk_in:
  lda tmp
@keep:
  sta ai_pad,x
  rts
rand_x:                    ; rand preserving X
  stx tmp+3
  jsr rand
  ldx tmp+3
  rts
ai_delay:  .byte 20, 11, 6
ai_jitter: .byte 15, 7, 7
ai_guard:  .byte 60, 140, 210        ; chance /256 to react
close_tbl: .byte M_LIGHT,M_LIGHT,M_LIGHT,M_LIGHT,M_HEAVY,M_HEAVY,M_HEAVY,M_LOW,M_LOW,M_SWEEP,M_SWEEP,M_THRUST,M_RUSH,$FF,$FF,M_LIGHT
