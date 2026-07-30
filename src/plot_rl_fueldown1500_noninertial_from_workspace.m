function fig = plot_rl_fueldown1500_noninertial_from_workspace(savePng)
%PLOT_RL_FUELDOWN1500_NONINERTIAL_FROM_WORKSPACE Plot Simulink run results.
% This function is intended for the model StopFcn.  It reads To Workspace
% timeseries variables created by rocket_landing_fueldown1500_noninertial.

if nargin < 1
    savePng = false;
end

stateTs = evalin('base', 'state_ts');
ctrlTs = evalin('base', 'ctrl_ts');
propTs = evalin('base', 'propulsion_ts');

[t, state] = tsToMatrix(stateTs, 22);
[tc, ctrl] = tsToMatrix(ctrlTs, 16);
[tp, prop] = tsToMatrix(propTs, 10);

theta = state(:,8) * 180/pi;
thetaRef = interp1(tc, ctrl(:,5)*180/pi, t, 'linear', 'extrap');
hRef = interp1(tc, ctrl(:,1), t, 'linear', 'extrap');
xyErr = hypot(state(:,1), state(:,2));
thetaErr = theta - thetaRef;

tEnd = t(end);
finalVz = state(end,6);
xyFinal = xyErr(end);
fuelLeft = state(end,17);

fig = figure('Name', 'rocket landing non-inertial simulation result', ...
    'Color', 'w', 'NumberTitle', 'off', 'Position', [40 50 1520 900]);
tl = tiledlayout(fig, 2, 3, 'TileSpacing', 'loose', 'Padding', 'loose');
title(tl, {'Rocket landing non-inertial 6DOF simulation result', ...
    sprintf('Final: v_z = %.2f m/s, xy error = %.2f m, fuel left = %.1f kg', ...
    finalVz, xyFinal, fuelLeft)});

nexttile(tl);
plot3(state(:,1)/1000, state(:,2)/1000, state(:,3)/1000, 'LineWidth', 1.35);
hold on;
plot3(state(1,1)/1000, state(1,2)/1000, state(1,3)/1000, ...
    'ko', 'MarkerFaceColor', 'k');
plot3(state(end,1)/1000, state(end,2)/1000, state(end,3)/1000, ...
    'ro', 'MarkerFaceColor', 'r');
grid on;
xlabel('x (km)');
ylabel('y (km)');
zlabel('h (km)');
title('3D trajectory');
view(42, 24);

nexttile(tl);
pH = plot(t, state(:,3), 'LineWidth', 1.2);
hold on;
pHref = plot(tc, ctrl(:,1), '--', 'LineWidth', 1.0);
yline(0, ':k', 'HandleVisibility', 'off');
xline(tEnd, ':r', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
ylabel('Altitude (m)');
title('Altitude tracking');
legend([pH pHref], {'h', 'h ref'}, 'Location', 'northeast', 'Box', 'off');

nexttile(tl);
pVx = plot(t, state(:,4), 'LineWidth', 1.05);
hold on;
pVy = plot(t, state(:,5), 'LineWidth', 1.05);
pVz = plot(t, state(:,6), 'LineWidth', 1.05);
yline(2, ':k', 'HandleVisibility', 'off');
yline(-2, ':k', 'HandleVisibility', 'off');
xline(tEnd, ':r', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
ylabel('Velocity (m/s)');
title('Velocity response');
legend([pVx pVy pVz], {'v_x', 'v_y', 'v_z'}, 'Location', 'southeast', 'Box', 'off');

nexttile(tl);
pTheta = plot(t, theta, 'LineWidth', 1.2);
hold on;
pThetaRef = plot(t, thetaRef, '--', 'LineWidth', 1.0);
xline(30, ':k', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
ylabel('Pitch angle (deg)');
title('Attitude tracking');
legend([pTheta pThetaRef], {'pitch', 'pitch ref'}, 'Location', 'southeast', 'Box', 'off');

nexttile(tl);
yyaxis left;
pTcmd = plot(tp, prop(:,2)/1000, '--', 'LineWidth', 1.0);
hold on;
pTact = plot(tp, prop(:,3)/1000, 'LineWidth', 1.2);
ylabel('Thrust (kN)');
yyaxis right;
pFuel = plot(tp, prop(:,5), 'LineWidth', 1.2);
ylabel('Fuel (kg)');
xline(tEnd, ':r', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
title('Engine and propellant');
legend([pTcmd pTact pFuel], {'T cmd', 'T actual', 'fuel'}, ...
    'Location', 'northeast', 'Box', 'off');

nexttile(tl);
yyaxis left;
pXY = plot(t, xyErr, 'LineWidth', 1.1);
hold on;
pHError = plot(t, abs(state(:,3)-hRef), 'LineWidth', 1.0);
yline(10, ':k', 'HandleVisibility', 'off');
ylabel('Position / altitude error (m)');
yyaxis right;
pAbsVz = plot(t, abs(state(:,6)), 'LineWidth', 1.1);
pPitchErr = plot(t, abs(thetaErr), 'LineWidth', 1.0);
yline(2, ':r', 'HandleVisibility', 'off');
xline(tEnd, ':r', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
ylabel('|v_z| (m/s) / |pitch error| (deg)');
title('Errors and landing metrics');
legend([pXY pHError pAbsVz pPitchErr], ...
    {'xy error', '|h-h ref|', '|v_z|', '|pitch error|'}, ...
    'Location', 'northeast', 'Box', 'off');

if savePng
    outPng = fullfile(pwd, 'rocket_landing_fueldown1500_noninertial_workspace_plot.png');
    saveas(fig, outPng);
    fprintf('Saved MATLAB figure PNG: %s\n', outPng);
end
end

function [time, data] = tsToMatrix(ts, width)
time = ts.Time(:);
data = squeeze(ts.Data);
if isvector(data)
    data = data(:).';
end
if size(data,1) == width && size(data,2) ~= width
    data = data.';
end
if size(data,2) ~= width
    error('Unexpected timeseries data size: %s', mat2str(size(ts.Data)));
end
end
