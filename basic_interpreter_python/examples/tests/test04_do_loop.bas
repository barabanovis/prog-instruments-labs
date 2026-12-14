' test04_do_loop.bas
DIM i AS INTEGER
DIM sum AS INTEGER
i := 1
sum := 0
DO
    sum := sum+i
    i := i+1
LOOP WHILE i <= 10
PRINT sum
