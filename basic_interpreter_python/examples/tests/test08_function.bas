' test08_function.bas
FUNCTION square(x AS INTEGER) AS INTEGER
    RETURN x * x
ENDFUNCTION

DIM r AS INTEGER
r := square(5)
PRINT r
