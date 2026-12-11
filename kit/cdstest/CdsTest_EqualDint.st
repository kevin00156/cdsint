// CdsTest_Check for two whole numbers, with both of them in the message.
FUNCTION CdsTest_EqualDint : BOOL
VAR_INPUT
    sName : STRING(80);
    nGot : DINT;
    nWanted : DINT;
END_VAR
CdsTest_EqualDint := CdsTest_Check(
    sName := sName,
    bOk := nGot = nWanted,
    sMessage := CONCAT(CONCAT('got ', DINT_TO_STRING(nGot)),
                       CONCAT(', wanted ', DINT_TO_STRING(nWanted))));
