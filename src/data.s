; The picture, font and tune. Every CPU reads these same bytes.

COLS == 21
ROWS == 15              ; the machine's own line follows as a 16th row

; '*' and '+' are lights. Each beat swaps them.
.section picture
.org $0280
picture::
    .picture "          *          "
    .picture "  .      /#\     .   "
    .picture "        /#*#\        "
    .picture ".      /+###*\    .  "
    .picture "        /#+#\        "
    .picture "   .   /##*##\       "
    .picture "      /*#####+\   .  "
    .picture "       /#+#*#\       "
    .picture " .    /###+###\      "
    .picture "     /#*#####*#\   . "
    .picture "    /+####*####+\    "
    .picture "  .      %%%         "
    .picture "====================="
    .picture "                     "
    .picture "   MERRY CHRISTMAS   "

; Only the first 1KB is visible to the 2650, so its line is stored here as the
; picture's last row.
name_cd2650::
    .byte " CENTRAL DATA - 2650 "

.section font
.org $0400
font::
    .font "font.txt"

; We Wish You a Merry Christmas. Pitch in bits 0-2, length in quavers above.
D4 = 0
E4 = 1
F4 = 2                  ; sharp
G4 = 3
A4 = 4
B4 = 5
C5 = 6
D5 = 7
Q = 1 << 3
C = 2 << 3
M = 4 << 3

.section tune
.org $0660
tune::
    .byte C+D4
    .byte C+G4, Q+G4, Q+A4, Q+G4, Q+F4
    .byte C+E4, C+E4, C+E4
    .byte C+A4, Q+A4, Q+B4, Q+A4, Q+G4
    .byte C+F4, C+D4, C+D4
    .byte C+B4, Q+B4, Q+C5, Q+B4, Q+A4
    .byte C+G4, C+E4, Q+D4, Q+D4
    .byte C+E4, C+A4, C+F4
    .byte M+G4, C+D4
    .byte C+G4, C+G4, C+G4
    .byte M+F4, C+F4
    .byte C+G4, C+F4, C+E4
    .byte M+D4, C+A4
    .byte C+B4, C+A4, C+G4
    .byte C+D5, C+D4, Q+D4, Q+D4
    .byte C+E4, C+A4, C+F4
    .byte M+G4
    .byte 0
