'Программа для демонстрации работы интерпретатора'

DIM n AS INTEGER
DIM i AS INTEGER
DIM fact AS INTEGER

n := 5
fact := 1
FOR i = 1 TO n
    fact := fact * i
NEXT i

PRINT "Факториал числа 5 равен:"
PRINT fact
