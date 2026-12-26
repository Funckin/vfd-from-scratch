% Builds and runs a Simulink model of an induction motor.
%
% The motor starts from standstill on a perfect three-phase supply, and the
% load comes on after 0.5 s. The result is compared with a hand calculation.
%
% Press Run. The model is saved as motor_model.slx in the same folder.
% Running the script again replaces that model.

clear; clc;

%% The supply and the load: change these to test
V_line = 400;       % V RMS between two phases
f      = 50;        % Hz
T_load = 26.7;      % Nm, comes on at t_load
t_load = 0.5;       % s
t_stop = 1.0;       % s

%% The motor: 4 kW, 400 V, 50 Hz, 1430 rpm
Rs = 1.405;         % ohm, stator resistance
Rr = 1.395;         % ohm, rotor resistance
Ll = 5.839e-3;      % H, leakage inductance, the same in stator and rotor
Lm = 0.1722;        % H, magnetizing inductance
J  = 0.0131;        % kg m^2, inertia
F  = 0.002985;      % Nm s, friction
p  = 2;             % pole pairs (4 poles)

%% The motor equations as matrices
% The three phases are written as two (alpha and beta), which is enough to
% describe them. The order is always: stator alpha, stator beta, rotor alpha, rotor beta.
V_peak = V_line * sqrt(2/3);                    % V, peak of one phase
to_ab  = 2/3 * [1 -1/2 -1/2; 0 sqrt(3)/2 -sqrt(3)/2; 0 0 0; 0 0 0];
L = [Ll+Lm 0 Lm 0; 0 Ll+Lm 0 Lm; Lm 0 Ll+Lm 0; 0 Lm 0 Ll+Lm];
L_inv = inv(L);                                 % current = L_inv * flux
R = diag([Rs Rs Rr Rr]);                        % voltage lost in the windings
G = p * [0 0 0 0; 0 0 0 0; 0 0 0 -1; 0 0 1 0];  % voltage made by the rotation
K = 1.5 * p * [0 -1 0 0; 1 0 0 0; 0 0 0 0; 0 0 0 0];    % torque = (K * flux) . current

%% Create an empty model
mdl = 'motor_model';
folder = fileparts(mfilename('fullpath'));
if isempty(folder), folder = pwd; end
load_system('simulink');
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl);
open_system(mdl);

% Keep the values inside the model, so that it also works on its own
ws = get_param(mdl, 'ModelWorkspace');
names = {'V_peak','f','T_load','t_load','to_ab','L_inv','R','G','K','J','F'};
for n = 1:numel(names)
    assignin(ws, names{n}, eval(names{n}));
end

%% Add the blocks
matrix = {'Multiplication', 'Matrix(K*u) (u vector)'};
block = @(lib, name, pos, varargin) add_block(['simulink/' lib], [mdl '/' name], 'Position', pos, varargin{:});

% Supply
block('Sources/Sine Wave', 'Phase A', [30  60 70 90],  'Amplitude','V_peak', 'Frequency','2*pi*f', 'Phase','0');
block('Sources/Sine Wave', 'Phase B', [30 130 70 160], 'Amplitude','V_peak', 'Frequency','2*pi*f', 'Phase','-2*pi/3');
block('Sources/Sine Wave', 'Phase C', [30 200 70 230], 'Amplitude','V_peak', 'Frequency','2*pi*f', 'Phase','2*pi/3');
block('Signal Routing/Mux', 'Three phases', [120 60 125 230], 'Inputs','3');
block('Math Operations/Gain', 'Three phases to two', [170 125 250 165], 'Gain','to_ab', matrix{:});

% Electrical part: flux and current
block('Math Operations/Sum', 'Voltage balance', [320 115 350 205], 'IconShape','rectangular', 'Inputs','+-+');
block('Continuous/Integrator', 'Flux', [410 140 450 180]);
block('Math Operations/Gain', 'Flux to current', [540 140 620 180], 'Gain','L_inv', matrix{:});
block('Math Operations/Gain', 'Winding resistance', [410 40 490 80], 'Gain','R', matrix{:}, 'Orientation','left');
block('Math Operations/Gain', 'Rotor flux turned', [540 250 620 290], 'Gain','G', matrix{:}, 'Orientation','left');
block('Math Operations/Product', 'Times speed', [410 250 450 290], 'Orientation','left');

% Torque
block('Math Operations/Gain', 'Torque matrix', [540 340 620 380], 'Gain','K', matrix{:});
block('Math Operations/Dot Product', 'Torque', [690 335 730 375]);

% Mechanical part: speed
block('Sources/Step', 'Load', [690 430 730 460], 'Time','t_load', 'Before','0', 'After','T_load');
block('Math Operations/Sum', 'Torque balance', [800 340 830 430], 'IconShape','rectangular', 'Inputs','+--');
block('Math Operations/Gain', 'Inertia', [870 365 930 405], 'Gain','1/J');
block('Continuous/Integrator', 'Speed', [970 365 1010 405]);
block('Math Operations/Gain', 'Friction', [870 460 930 500], 'Gain','F', 'Orientation','left');

% Results
block('Math Operations/Gain', 'rad per s to rpm', [1070 365 1140 405], 'Gain','30/pi');
block('Math Operations/Gain', 'Current in phase A', [1070 140 1140 180], 'Gain','[1 0 0 0]', matrix{:});
block('Sinks/Scope', 'Scope', [1230 240 1270 320]);
scope = get_param([mdl '/Scope'], 'ScopeConfiguration');
scope.NumInputPorts = '3';
scope.LayoutDimensions = [3 1];
block('Sinks/To Workspace', 'Save speed',   [1230 370 1310 400], 'VariableName','speed_rpm', 'SaveFormat','Timeseries');
block('Sinks/To Workspace', 'Save torque',  [1230 430 1310 460], 'VariableName','torque',    'SaveFormat','Timeseries');
block('Sinks/To Workspace', 'Save current', [1230 100 1310 130], 'VariableName','currents',  'SaveFormat','Timeseries');

%% Connect them
wires = {
    'Phase A/1',             'Three phases/1'
    'Phase B/1',             'Three phases/2'
    'Phase C/1',             'Three phases/3'
    'Three phases/1',        'Three phases to two/1'
    'Three phases to two/1', 'Voltage balance/1'
    'Winding resistance/1',  'Voltage balance/2'
    'Times speed/1',         'Voltage balance/3'
    'Voltage balance/1',     'Flux/1'
    'Flux/1',                'Flux to current/1'
    'Flux/1',                'Rotor flux turned/1'
    'Flux/1',                'Torque matrix/1'
    'Flux to current/1',     'Winding resistance/1'
    'Rotor flux turned/1',   'Times speed/1'
    'Speed/1',               'Times speed/2'
    'Torque matrix/1',       'Torque/1'
    'Flux to current/1',     'Torque/2'
    'Torque/1',              'Torque balance/1'
    'Load/1',                'Torque balance/2'
    'Friction/1',            'Torque balance/3'
    'Torque balance/1',      'Inertia/1'
    'Inertia/1',             'Speed/1'
    'Speed/1',               'Friction/1'
    'Speed/1',               'rad per s to rpm/1'
    'Flux to current/1',     'Current in phase A/1'
    'rad per s to rpm/1',    'Scope/1'
    'Torque/1',              'Scope/2'
    'Current in phase A/1',  'Scope/3'
    'rad per s to rpm/1',    'Save speed/1'
    'Torque/1',              'Save torque/1'
    'Flux to current/1',     'Save current/1'};
for n = 1:size(wires, 1)
    add_line(mdl, wires{n,1}, wires{n,2}, 'autorouting', 'on');
end

%% Run it
set_param(mdl, 'StopTime', num2str(t_stop), 'Solver', 'ode45', 'MaxStep', '1e-4', 'RelTol', '1e-5');
save_system(mdl, fullfile(folder, [mdl '.slx']));
out = sim(Simulink.SimulationInput(mdl));

t = out.speed_rpm.Time;
speed  = squeeze(out.speed_rpm.Data);
torque = squeeze(out.torque.Data);
i_ab   = out.currents.Data;                                 % one column for each current
i_rms  = sqrt(i_ab(:,1).^2 + i_ab(:,2).^2) / sqrt(2);       % A RMS in one phase

%% Hand calculation with the equivalent circuit
w  = 2*pi*f;
Zm = 1i*w*Lm;
Zr = @(s) Rr./s + 1i*w*Ll;                                  % rotor at slip s
Is = @(s) V_peak/sqrt(2) ./ (Rs + 1i*w*Ll + Zm*Zr(s)./(Zm + Zr(s)));
Ir = @(s) Is(s) .* Zm ./ (Zm + Zr(s));
Te = @(s) 3 * abs(Ir(s)).^2 .* Rr./s / (w/p);
slip = @(T) fzero(@(s) Te(s) - T - F*(1-s)*w/p, [1e-6 0.15]);   % where the torques are equal
s0 = slip(0);
s1 = slip(T_load);
rpm = @(s) 60*f/p * (1-s);

%% Compare
before = t > t_load-0.05 & t < t_load;
last   = t > t_stop-0.05;
avg = @(x, part) trapz(t(part), x(part)) / (max(t(part)) - min(t(part)));
result = table( ...
    [avg(speed,before); avg(torque,before); avg(i_rms,before); avg(speed,last); avg(torque,last); avg(i_rms,last)], ...
    [rpm(s0); Te(s0); abs(Is(s0)); rpm(s1); Te(s1); abs(Is(s1))], ...
    'VariableNames', {'Simulink','ByHand'}, ...
    'RowNames', {'No load: speed (rpm)','No load: torque (Nm)','No load: current (A RMS)', ...
                 'With load: speed (rpm)','With load: torque (Nm)','With load: current (A RMS)'});
disp(result)
fprintf('Highest current during the start: %.0f A\n', max(abs(i_ab(:,1))));

%% Plot
figure('Name', 'Motor', 'Color', 'w');
tiledlayout(3, 1, 'TileSpacing', 'compact');
curves = {speed, 'Speed (rpm)'; torque, 'Torque (Nm)'; i_ab(:,1), 'Current, phase A (A)'};
for n = 1:3
    nexttile;
    plot(t, curves{n,1}, 'LineWidth', 1.2);
    ylabel(curves{n,2});
    xline(t_load, '--');
    grid on;
end
xlabel('Time (s)');
