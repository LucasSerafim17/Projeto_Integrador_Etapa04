PROGRAM Main
VAR
    Start : BOOL := FALSE;
    Sensor : BOOL;
    Motor : BOOL := FALSE;
    Velocidade : REAL := 0.5;
    Botao : BOOL;
    ResetFisico : BOOL;
    Reset : BOOL := FALSE;
    Contador : CTU;
    Quantidade : INT;
    Limite : INT := 10;
    StartAnterior : BOOL := FALSE;
    EmMarcha : BOOL := FALSE;
END_VAR

// Reset fisico e remoto independentes.
Contador(CU := Sensor, R := Reset OR ResetFisico, PV := Limite);
Quantidade := Contador.CV;

// Parada tem prioridade; nova partida exige borda de subida.
IF Reset OR ResetFisico OR NOT Start OR Botao OR Contador.Q OR (Limite < 1) THEN
    EmMarcha := FALSE;
ELSIF Start AND NOT StartAnterior THEN
    EmMarcha := TRUE;
END_IF;

Motor := EmMarcha;
StartAnterior := Start;
END_PROGRAM
