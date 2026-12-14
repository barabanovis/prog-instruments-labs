' test09_rec_fact.bas -- рекурсивный факториал
FUNCTION fact(n AS INTEGER) AS INTEGER
    IF n <= 1 THEN
	RETURN 1
    ELSE
	RETURN n * fact(n-1)
    ENDIF
ENDFUNCTION

DIM r AS INTEGER
r := fact(5)
PRINT r

