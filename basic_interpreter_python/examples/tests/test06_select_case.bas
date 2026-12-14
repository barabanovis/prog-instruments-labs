' test06_select_case.bas
DIM n AS INTEGER
n := 2
SELECT CASE n
    CASE 1:
	PRINT "one"
    CASE 2:
	PRINT "two"
    CASE 3:
	PRINT "three"
    CASE 4:
	PRINT "four"
    CASE ELSE:
	PRINT "other"
ENDSELECT

