// cdsint's test kit (kit/cdstest/README.md). plc test reads these names back
// through read_value(), so they change only together with cds/core/plc_tests.py.
VAR_GLOBAL CONSTANT
    // How many tests are kept by name. More are counted, and plc test fails
    // the run rather than report a pass it cannot show.
    CAPACITY : INT := 200;
END_VAR
VAR_GLOBAL
    // Set by the test program when every test has run; plc test waits for it.
    bDone : BOOL;
    // Every call to CdsTest_Check, and the ones that failed.
    nTests : INT;
    nFailed : INT;
    // How many of them are in aTests, at most CAPACITY.
    nStored : INT;
    aTests : ARRAY[1..CAPACITY] OF CdsTestCase;
END_VAR
