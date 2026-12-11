// One test as plc test reads it back: its name, whether it passed, and what
// it said when it did not.
TYPE CdsTestCase :
STRUCT
    sName : STRING(80);
    bPassed : BOOL;
    sMessage : STRING(200);
END_STRUCT
END_TYPE
