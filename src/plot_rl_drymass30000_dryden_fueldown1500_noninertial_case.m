function fig = plot_rl_drymass30000_dryden_fueldown1500_noninertial_case(matFile, outPng)
%PLOT_RL_DRYMASS30000_DRYDEN_FUELDOWN1500_NONINERTIAL_CASE Plot one annotated case.

S = load(matFile, 'simOut', 'summary', 'rocketD');
simOut = S.simOut;
summary = S.summary;

stateTs = simOut.get('state_ts');
ctrlTs = simOut.get('ctrl_ts');
propTs = simOut.get('propulsion_ts');

[t, state] = tsToMatrix(stateTs, 22);
[tc, ctrl] = tsToMatrix(ctrlTs, 16);
[tp, prop] = tsToMatrix(propTs, 10);

theta = state(:,8) * 180/pi;
thetaRef = interp1(tc, ctrl(:,5)*180/pi, t, 'linear', 'extrap');
thetaErr = theta - thetaRef;
hRef = interp1(tc, ctrl(:,1), t, 'linear', 'extrap');
xyErr = hypot(state(:,1), state(:,2));

tEnd = summary.t_end_s;
settleTime = summary.pitch_tracking_settle_time_s;
finalVz = summary.final_vz_mps;
xyError = summary.xy_error_m;
fuelLeft = summary.fuel_remaining_kg;
overshoot = summary.pitch_tracking_overshoot_pct;

fig = figure('Name', sprintf('Non-inertial 6DOF Case %d', summary.case_id), ...
    'Color', 'w', 'NumberTitle', 'off', 'Visible', 'off', ...
    'Position', [40 50 1520 900]);
tl = tiledlayout(fig, 2, 3, 'TileSpacing', 'loose', 'Padding', 'loose');
title(tl, {sprintf('6DOF Dryden rocket landing with rotating-frame terms - case %d: %s', ...
    summary.case_id, char(summary.case_name)), ...
    sprintf('Final: v_z = %.2f m/s, xy error = %.2f m, overshoot = %.2f%%, settle = %.2f s, fuel left = %.1f kg', ...
    finalVz, xyError, overshoot, settleTime, fuelLeft)}, 'Interpreter', 'none');

nexttile(tl);
plot3(state(:,1)/1000, state(:,2)/1000, state(:,3)/1000, 'LineWidth', 1.4);
hold on;
plot3(state(1,1)/1000, state(1,2)/1000, state(1,3)/1000, ...
    'ko', 'MarkerFaceColor', 'k');
plot3(state(end,1)/1000, state(end,2)/1000, state(end,3)/1000, ...
    'ro', 'MarkerFaceColor', 'r');
grid on;
xlabel('Horizontal position x (km)');
ylabel('Crossrange y (km)');
zlabel('Altitude h (km)');
title('3D trajectory');
view(42, 24);

nexttile(tl);
pH = plot(t, state(:,3), 'LineWidth', 1.2);
hold on;
pHref = plot(tc, ctrl(:,1), '--', 'LineWidth', 1.0);
xline(tEnd, ':r', 'HandleVisibility', 'off');
yline(0, ':k', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
ylabel('Altitude (m)');
title('Altitude tracking');
legend([pH pHref], {'h','h ref'}, 'Location', 'northeast', 'Box', 'off');

nexttile(tl);
pVx = plot(t, state(:,4), 'LineWidth', 1.1);
hold on;
pVy = plot(t, state(:,5), 'LineWidth', 1.1);
pVz = plot(t, state(:,6), 'LineWidth', 1.1);
xline(tEnd, ':r', 'HandleVisibility', 'off');
yline(2, ':k', 'HandleVisibility', 'off');
yline(-2, ':k', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
ylabel('Velocity (m/s)');
title('Velocity response');
legend([pVx pVy pVz], {'v_x','v_y','v_z'}, 'Location', 'southeast', 'Box', 'off');

nexttile(tl);
pTheta = plot(t, theta, 'LineWidth', 1.2);
hold on;
pThetaRef = plot(t, thetaRef, '--', 'LineWidth', 1.0);
if isfinite(settleTime)
    xline(settleTime, ':g', 'HandleVisibility', 'off');
else
    text(0.55*max(t), max(theta), 'not settled < 30 s', ...
        'Color', 'r', 'FontWeight', 'bold');
end
xline(30, ':k', 'HandleVisibility', 'off');
grid on;
xlabel('Time (s)');
ylabel('Pitch angle (deg)');
title('Attitude tracking');
legend([pTheta pThetaRef], {'pitch','pitch ref'}, 'Location', 'southeast', 'Box', 'off');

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
legend([pTcmd pTact pFuel], {'T cmd','T actual','fuel'}, ...
    'Location', 'northeast', 'Box', 'off');

nexttile(tl);
yyaxis left;
pXY = plot(t, xyErr, 'LineWidth', 1.15);
hold on;
pHError = plot(t, abs(state(:,3)-hRef), 'LineWidth', 1.0);
yline(10, ':k', 'HandleVisibility', 'off');
ylabel('Position / altitude error (m)');
yyaxis right;
pAbsVz = plot(t, abs(state(:,6)), 'LineWidth', 1.1);
pPitchErr = plot(t, abs(thetaErr), 'LineWidth', 1.0);
yline(2, ':r', 'HandleVisibility', 'off');
xline(tEnd, ':r', 'HandleVisibility', 'off');
if isfinite(settleTime)
    xline(settleTime, ':g', 'HandleVisibility', 'off');
end
grid on;
xlabel('Time (s)');
ylabel('|v_z| (m/s) / |pitch error| (deg)');
title('Errors and landing metrics');
legend([pXY pHError pAbsVz pPitchErr], ...
    {'xy error','|h-h ref|','|v_z|','|pitch error|'}, ...
    'Location', 'northeast', 'Box', 'off');

axs = findall(fig, 'Type', 'axes');
for ax = axs.'
    try
        ax.Toolbar.Visible = 'off';
    catch
    end
end
set(fig, 'Renderer', 'painters');
print(fig, outPng, '-dpng', '-r150');
fprintf('Saved annotated result figure: %s\n', fullfile(pwd, outPng));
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
