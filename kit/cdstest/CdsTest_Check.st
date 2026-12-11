// Record one test: counted always, kept by name while there is room.
// Returns bOk, so a test can go on only when what it needs held.
FUNCTION CdsTest_Check : BOOL
VAR_INPUT
    sName : STRING(80);
    bOk : BOOL;
    sMessage : STRING(200);
END_VAR
CdsTest.nTests := CdsTest.nTests + 1;
IF NOT bOk THEN
    CdsTest.nFailed := CdsTest.nFailed + 1;
END_IF
IF CdsTest.nStored < CdsTest.CAPACITY THEN
    CdsTest.nStored := CdsTest.nStored + 1;
    CdsTest.aTests[CdsTest.nStored].sName := sName;
    CdsTest.aTests[CdsTest.nStored].bPassed := bOk;
    IF bOk THEN
        CdsTest.aTests[CdsTest.nStored].sMessage := '';
    ELSE
        CdsTest.aTests[CdsTest.nStored].sMessage := sMessage;
    END_IF
END_IF
CdsTest_Check := bOk;
