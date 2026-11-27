PROGRAM Main

VAR
    Start : BOOL := FALSE;
    Reset : BOOL := FALSE;
    Sensor : BOOL;
    Motor : BOOL := FALSE;
    Velocidade : REAL := 0.5;
    Contador : CTU;
    Quantidade : INT;
    Limite : INT := 10;
    StartAnterior : BOOL := FALSE;
END_VAR

// Reset atua somente no contador
Contador(CU := Sensor, R := Reset, PV := Limite);
Quantidade := Contador.CV;

// Start mantido; parada por meta tem prioridade
IF NOT Start OR Contador.Q OR (Limite < 1) THEN
    Motor := FALSE;
ELSIF Start AND NOT StartAnterior THEN
    Motor := TRUE;
END_IF;

// Evita partida automatica apos reset ou alteracao da meta
StartAnterior := Start;

END_PROGRAM
