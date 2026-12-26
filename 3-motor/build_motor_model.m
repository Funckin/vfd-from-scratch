% A simple motor in Simulink.
%
% The idea: the more the motor lags behind the magnetic field, the harder it pulls.
%
%   torque       = k * (field speed - motor speed)
%   acceleration = (torque - load) / J
%
% Press Run. The model is saved as simple_motor.slx in the same folder.
% Running the script again replaces that model.

clear; clc;

%% 1. The values
f_end  = 25;        % Hz, the frequency from the inverter
t_ramp = 1;         % s, the time to reach f_end
T_load = 10;        % Nm, the load on the shaft
t_load = 2;         % s, when the load comes on
t_stop = 3;         % s, when the simulation ends

J = 0.0131;         % kg m^2, inertia of the motor
p = 2;              % pole pairs (4 poles)

% k comes from the nameplate: 4 kW and 1430 rpm at 50 Hz
w_field = 2*pi*50/p;            % rad/s, the field speed at 50 Hz (1500 rpm)
w_rated = 1430 * pi/30;         % rad/s, the motor speed at full load
T_rated = 4000 / w_rated;       % Nm, torque = power / speed
k = T_rated / (w_field - w_rated);      % Nm per rad/s

%% 2. Create an empty model
mdl = 'simple_motor';
folder = fileparts(mfilename('fullpath'));
if isempty(folder), folder = pwd; end
load_system('simulink');
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl);
open_system(mdl);

%% 3. Add the blocks, from left to right
% The four numbers are the position: left, top, right, bottom

% From frequency to field speed
add_block('simulink/Sources/Ramp', [mdl '/Frequency'], ...
    'Position', [30 100 70 130], 'Slope', num2str(f_end/t_ramp));
add_block('simulink/Discontinuities/Saturation', [mdl '/Stop at end frequency'], ...
    'Position', [110 100 150 130], 'UpperLimit', num2str(f_end), 'LowerLimit', '0');
add_block('simulink/Math Operations/Gain', [mdl '/Field speed'], ...
    'Position', [200 95 260 135], 'Gain', ['2*pi/' num2str(p)]);

% From lag to torque
add_block('simulink/Math Operations/Sum', [mdl '/Lag'], ...
    'Position', [310 95 335 145], 'IconShape', 'rectangular', 'Inputs', '+-');
add_block('simulink/Math Operations/Gain', [mdl '/Torque'], ...
    'Position', [380 100 440 140], 'Gain', num2str(k, 8));

% From torque to speed
add_block('simulink/Sources/Step', [mdl '/Load'], ...
    'Position', [380 190 420 220], 'Time', num2str(t_load), 'Before', '0', 'After', num2str(T_load));
add_block('simulink/Math Operations/Sum', [mdl '/Torque left over'], ...
    'Position', [490 95 515 145], 'IconShape', 'rectangular', 'Inputs', '+-');
add_block('simulink/Math Operations/Gain', [mdl '/Acceleration'], ...
    'Position', [560 100 620 140], 'Gain', ['1/' num2str(J)]);
add_block('simulink/Continuous/Integrator', [mdl '/Motor speed'], ...
    'Position', [670 100 710 140]);

% Show the result
add_block('simulink/Math Operations/Gain', [mdl '/To rpm'], ...
    'Position', [770 100 830 140], 'Gain', '30/pi');
add_block('simulink/Sinks/Scope', [mdl '/Scope'], ...
    'Position', [890 100 930 140]);
add_block('simulink/Sinks/To Workspace', [mdl '/Save speed'], ...
    'Position', [890 180 970 210], 'VariableName', 'speed_rpm', 'SaveFormat', 'Timeseries');

%% 4. Connect the blocks
% The number after / is which input or output to use
add_line(mdl, 'Frequency/1',             'Stop at end frequency/1', 'autorouting', 'on');
add_line(mdl, 'Stop at end frequency/1', 'Field speed/1',           'autorouting', 'on');
add_line(mdl, 'Field speed/1',           'Lag/1',                   'autorouting', 'on');
add_line(mdl, 'Lag/1',                   'Torque/1',                'autorouting', 'on');
add_line(mdl, 'Torque/1',                'Torque left over/1',      'autorouting', 'on');
add_line(mdl, 'Load/1',                  'Torque left over/2',      'autorouting', 'on');
add_line(mdl, 'Torque left over/1',      'Acceleration/1',          'autorouting', 'on');
add_line(mdl, 'Acceleration/1',          'Motor speed/1',           'autorouting', 'on');
add_line(mdl, 'Motor speed/1',           'Lag/2',                   'autorouting', 'on');    % the loop back
add_line(mdl, 'Motor speed/1',           'To rpm/1',                'autorouting', 'on');
add_line(mdl, 'To rpm/1',                'Scope/1',                 'autorouting', 'on');
add_line(mdl, 'To rpm/1',                'Save speed/1',            'autorouting', 'on');

%% 5. Run the model
set_param(mdl, 'StopTime', num2str(t_stop), 'MaxStep', '1e-3');
save_system(mdl, fullfile(folder, [mdl '.slx']));
out = sim(Simulink.SimulationInput(mdl));
t = out.speed_rpm.Time;
speed = squeeze(out.speed_rpm.Data);

%% 6. Compare with a hand calculation
no_load   = 60*f_end/p;                     % rpm, the same speed as the field
with_load = no_load - T_load/k * 30/pi;     % rpm, the motor lags by T_load/k

fprintf('Without load: %.1f rpm (by hand %.1f rpm)\n', mean(speed(t > t_load-0.1 & t < t_load)), no_load);
fprintf('With load:    %.1f rpm (by hand %.1f rpm)\n', speed(end), with_load);

%% 7. Plot
figure('Name', 'Simple motor', 'Color', 'w');
plot(t, speed, 'LineWidth', 1.5);
xline(t_load, '--', 'Load comes on');
xlabel('Time (s)');
ylabel('Speed (rpm)');
grid on;
