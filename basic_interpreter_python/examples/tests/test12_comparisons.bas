' test12_comparisons.bas — проверка операций сравнения
DIM a AS INTEGER
DIM b AS INTEGER
DIM r1 AS INTEGER
DIM r2 AS INTEGER
DIM r3 AS INTEGER
DIM r4 AS INTEGER
DIM r5 AS INTEGER
DIM r6 AS INTEGER

a := 5
b := 10

' Сравниваем a и b (5 и 10)
r1 := a < b
r2 := a <= b
r3 := a > b
r4 := a >= b
r5 := a = b
r6 := a <> b

PRINT "5 < 10:"
PRINT r1
PRINT "5 <= 10:"
PRINT r2
PRINT "5 > 10:"
PRINT r3
PRINT "5 >= 10:"
PRINT r4
PRINT "5 = 10:"
PRINT r5
PRINT "5 <> 10:"
PRINT r6

' Теперь сравним равные числа (5 и 5)
b := 5
PRINT "5 = 5:"
PRINT a = b
PRINT "5 <> 5:"
PRINT a <> b
PRINT "5 <= 5:"
PRINT a <= b
PRINT "5 >= 5:"
PRINT a >= b
