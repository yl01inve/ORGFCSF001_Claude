; Copyright (C) 2026 YuLiangSun
; SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
; 2A03 only: 2 pulse, triangle, noise, DPCM. No expansion audio.
.segment "CODE"
sound_init:
  lda #$0F
  sta $4015
  lda #$08
  sta $4001
  sta $4005
  lda #$30
  sta $4000
  sta $4004
  sta $400C
  rts
music_start:               ; A = 1 title, 2 battle
  cmp mus_on
  beq :+
  sta mus_on
  lda #0
  sta mus_step
  sta mus_t
: rts
music_stop:
  lda #0
  sta mus_on
  lda #$30
  sta $4000
  lda #$80
  sta $4008
  rts

sfx:                       ; A = 1 swing, 2 cursor, 3 flourish, 4 block
  cmp #1
  bne :+
  lda #7
  sta sfx_nt
  rts
: cmp #4
  bne :+
  sta sfx_p
  lda #8
  sta sfx_pt
  rts
: sta sfx_p
  cmp #2
  beq :+
  lda #30
  sta sfx_pt
  rts
: lda #5
  sta sfx_pt
  rts

dmc:                       ; A = sample id
  stx tmp+1
  tax
  lda #$0F
  sta $4015
  sta $4010
  lda smp_addr,x
  sta $4012
  lda smp_len,x
  sta $4013
  lda #32
  sta $4011
  lda #$1F
  sta $4015
  ldx tmp+1
  rts
smp_addr: .byte <((smp0-$C000)/64), <((smp1-$C000)/64)
smp_len:  .byte SMP0_LEN, SMP1_LEN

sound_tick:
  ; --- effects on pulse 2
  lda sfx_pt
  beq @nop
  dec sfx_pt
  bne :+
  lda #$30
  sta $4004
  jmp @nop
: lda sfx_p
  cmp #3
  bne :+
  lda sfx_pt               ; rising flourish
  and #7
  asl
  asl
  asl
  clc
  adc sfx_pt
  asl
  adc #$40
  bne @p2
: cmp #4
  bne :+
  lda sfx_pt               ; metallic tick
  lsr
  lda #$38
  bcc @p2
  lda #$2A
  bne @p2
: lda #$70
@p2:
  sta $4006
  lda #0
  sta $4007
  lda #$BA
  sta $4004
@nop:
  ; --- swing on noise
  lda sfx_nt
  beq @music
  dec sfx_nt
  bne :+
  lda #$30
  sta $400C
  bne @music
: ora #$30
  sta $400C
  lda sfx_nt
  clc
  adc #2
  sta $400E
  lda #8
  sta $400F
@music:
  lda mus_on
  jeq @done
  dec mus_t
  jpl @done
  lda #8
  sta mus_t
  ldx mus_step
  inx
  cpx #64
  bcc :+
  ldx #0
: stx mus_step
  lda mus_on
  cmp #2
  beq :+
  lda #13                  ; slower on the title screen
  sta mus_t
: lda melody,x
  beq @bass
  tay
  lda per_lo,y
  sta $4002
  lda per_hi,y
  sta $4003
  lda #$83                 ; plucked, decaying envelope
  sta $4000
@bass:
  txa
  and #3
  bne @drum
  txa
  lsr
  lsr
  tay
  lda bass,y
  tay
  lda per_lo,y
  sta $400A
  lda per_hi,y
  sta $400B
  lda #$30
  sta $4008
@drum:
  lda mus_on
  cmp #2
  bne @done
  lda sfx_nt
  bne @done
  txa
  and #7
  bne :+
  lda #$01                 ; taiko: low noise, decaying
  sta $400C
  lda #$0E
  sta $400E
  lda #8
  sta $400F
  rts
: cmp #6
  bne @done
  lda #$00
  sta $400C
  lda #$05
  sta $400E
  lda #8
  sta $400F
@done:
  rts

; miyako-bushi scale.  1=D3 2=Eb3 3=G3 4=A3 5=Bb3 6=D4 7=Eb4 8=G4 9=A4 10=Bb4 11=D5 12=Eb5
per_lo: .byte 0, <761, <718, <570, <507, <479, <380, <358, <284, <253, <239, <189, <179
per_hi: .byte 8, >761, >718, >570, >507, >479, >380, >358, >284, >253, >239, >189, >179
melody:
  .byte 6,0,0,8, 9,0,10,9, 8,0,7,0, 6,0,0,0,  9,0,10,0, 11,0,0,10, 9,8,9,0, 9,0,0,0
  .byte 11,0,12,11, 10,0,9,0, 10,9,8,0, 7,0,6,0,  8,0,9,0, 8,7,6,0, 4,0,5,0, 6,0,0,0
bass: .byte 1,1,3,1, 4,4,5,4, 1,3,5,4, 3,3,2,1
