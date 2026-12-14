' test13_logic.bas — проверка логических операций AND, OR, NOT
DIM t AS INTEGER
DIM f AS INTEGER
DIM r1 AS INTEGER
DIM r2 AS INTEGER
DIM r3 AS INTEGER
DIM r4 AS INTEGER

t := 1
f := 0

' --- AND ---
PRINT "1 AND 1:"
PRINT t AND t
PRINT "1 AND 0:"
PRINT t AND f
PRINT "0 AND 1:"
PRINT f AND t
PRINT "0 AND 0:"
PRINT f AND f

' --- OR ---
PRINT "1 OR 1:"
PRINT t OR t
PRINT "1 OR 0:"
PRINT t OR f
PRINT "0 OR 1:"
PRINT f OR t
PRINT "0 OR 0:"
PRINT f OR f

' --- NOT ---
PRINT "NOT 1:"
PRINT NOT t
PRINT "NOT 0:"
PRINT NOT f

' --- Комбинированные выражения (приоритет: NOT > AND > OR) ---
PRINT "NOT 0 AND 1:"
PRINT NOT f AND t
PRINT "1 OR 0 AND 0:"
PRINT t OR f AND f
PRINT "NOT (0 OR 0):"
PRINT NOT (f OR f)
PRINT "(1 AND 0) OR (0 AND 1):"
PRINT (t AND f) OR (f AND t)
