function summary = run_rl_drymass30000_dryden_fueldown1500_noninertial_case(caseId, solverMode, makePlot)
%RUN_RL_DRYMASS30000_DRYDEN_CASE Run one dry-mass corrected 6DOF case.

if nargin < 1
    caseId = 6;
end
if nargin < 2
    solverMode = "saved";
end
if nargin < 3
    makePlot = true;
end

model = build_rl_drymass30000_dryden_fueldown1500_noninertial(caseId);
rocketD = rl_drymass30000_dryden_fueldown1500_noninertial_params(caseId);
assignin('base', 'rocketD', rocketD);

simArgs = {'StopTime', num2str(rocketD.stop_time), ...
    'ReturnWorkspaceOutputs', 'on'};
if strcmpi(string(solverMode), "fast")
    simArgs = [simArgs, {'Solver', 'ode4', 'FixedStep', '0.01'}]; %#ok<AGROW>
end
simOut = sim(model, simArgs{:});

matName = sprintf('rocket_landing_drymass30000_dryden_fueldown1500_noninertial_case%d.mat', caseId);
pngName = sprintf('rocket_landing_drymass30000_dryden_fueldown1500_noninertial_case%d_annotated.png', caseId);
summary = summarizeAdaptiveCase(simOut, fullfile(pwd, pngName), rocketD, solverMode);
save(matName, 'simOut', 'summary', 'rocketD');
exportCaseCsv(simOut, caseId);
if makePlot
    fig = plot_rl_drymass30000_dryden_fueldown1500_noninertial_case(matName, pngName);
    close(fig);
end

fprintf(['case %d %s: t %.2f s, h %.3f m, vz %.3f m/s, ' ...
    'xy %.3f m, overshoot %.2f%%, settle %.2f s, fuel left %.2f kg, pass %d\n'], ...
    caseId, rocketD.case_name, summary.t_end_s, summary.final_h_m, ...
    summary.final_vz_mps, summary.xy_error_m, ...
    summary.pitch_tracking_overshoot_pct, ...
    summary.pitch_tracking_settle_time_s, summary.fuel_remaining_kg, ...
    summary.pass_all);
end

function exportCaseCsv(simOut, caseId)
prefix = sprintf('rocket_landing_drymass30000_dryden_fueldown1500_noninertial_case%d', caseId);
[t, state] = tsToMatrix(simOut.get('state_ts'), 22);
[tc, ctrl] = tsToMatrix(simOut.get('ctrl_ts'), 16);
[tp, prop] = tsToMatrix(simOut.get('propulsion_ts'), 10);
[te, env] = tsToMatrix(simOut.get('env_ts'), 17);
writematrix([t, state], [prefix '_state.csv']);
writematrix([tc, ctrl], [prefix '_ctrl.csv']);
writematrix([tp, prop], [prefix '_propulsion.csv']);
writematrix([te, env], [prefix '_env.csv']);
end

function summary = summarizeAdaptiveCase(simOut, png, rocket, solverMode)
stateTs = simOut.get('state_ts');
ctrlTs = simOut.get('ctrl_ts');
propTs = simOut.get('propulsion_ts');
envTs = simOut.get('env_ts');
[t, state] = tsToMatrix(stateTs, 22);
[tc, ctrl] = tsToMatrix(ctrlTs, 16);
[tp, prop] = tsToMatrix(propTs, 10);
[te, env] = tsToMatrix(envTs, 17); %#ok<ASGLU>

final = state(end,:).';
theta = state(:,8) * 180/pi;
thetaRef = interp1(tc, ctrl(:,5)*180/pi, t, 'linear', 'extrap');
err = theta - thetaRef;
err0 = err(1);
stepSize = max(abs(err0), 1);
recoveryIdx = t >= 2 & t <= min(30, t(end));
if any(recoveryIdx)
    overshoot = max(0, max(err(recoveryIdx))) / stepSize * 100;
else
    overshoot = inf;
end
band = 2;
settle = inf;
for k = 1:numel(t)
    if t(k) > 30
        break;
    end
    idx = t >= t(k) & t <= min(t(k) + 5, min(30, t(end)));
    if any(idx) && all(abs(err(idx)) <= band)
        settle = t(k);
        break;
    end
end

summary = struct();
summary.model = "rocket_landing_fueldown1500_noninertial";
summary.case_id = rocket.case_id;
summary.case_name = string(rocket.case_name);
summary.initial_mass_kg = rocket.m0;
summary.fuel_initial_kg = rocket.fuel0;
summary.dry_mass_kg = rocket.dry_mass;
summary.Isp_s = rocket.Isp;
summary.Tmax_kN = rocket.Tmax/1000;
summary.wind_enable = rocket.wind_enable;
summary.actuator_bypass = rocket.actuator_bypass;
summary.controller_mode = rocket.controller_mode;
summary.noninertial_enable = rocket.noninertial_enable;
summary.latitude_deg = rocket.latitude*180/pi;
summary.earth_rate_radps = rocket.earth_rate;
summary.tvc_max_deg = rocket.tvc_max*180/pi;
summary.tvc_wn_radps = rocket.tvc_wn;
summary.tvc_zeta = rocket.tvc_zeta;
summary.tvc_rate_limit_degps = rocket.tvc_rate_limit*180/pi;
summary.thrust_tau_s = rocket.thrust_tau;
summary.solver_mode = string(solverMode);
summary.Kpx = rocket.Kpx;
summary.Kdx = rocket.Kdx;
summary.Kpz = rocket.Kpz;
summary.Kdz = rocket.Kdz;
summary.t_end_s = t(end);
summary.final_h_m = final(3);
summary.final_vx_mps = final(4);
summary.final_vz_mps = final(6);
summary.xy_error_m = hypot(final(1), final(2));
summary.pitch_final_deg = final(8)*180/pi;
summary.pitch_ref_final_deg = thetaRef(end);
summary.pitch_tracking_overshoot_pct = overshoot;
summary.pitch_tracking_settle_time_s = settle;
summary.fuel_remaining_kg = final(17);
summary.mass_final_kg = final(18);
summary.total_prop_used_kg = rocket.fuel0 - final(17);
summary.total_impulse_Ns = trapz(tp, prop(:,3));
summary.max_wind_mps = max(vecnorm(env(:,5:7), 2, 2));
summary.max_gust_mps = max(vecnorm(env(:,11:13), 2, 2));
summary.max_abs_alpha_deg = max(abs(env(:,14))) * 180/pi;
summary.max_abs_beta_deg = max(abs(env(:,15))) * 180/pi;
summary.max_qbar_Pa = max(env(:,16));
summary.max_noninertial_accel_mps2 = maxNoninertialAccel(state(:,1:6), rocket);
summary.pass_v = abs(final(6)) < rocket.v_land_limit;
summary.pass_xy = hypot(final(1), final(2)) < rocket.xy_land_limit;
summary.pass_pitch_overshoot = overshoot < rocket.pitch_overshoot_limit_pct;
summary.pass_pitch_settle = settle < rocket.pitch_settle_limit_s;
summary.pass_all = summary.pass_v && summary.pass_xy && ...
    summary.pass_pitch_overshoot && summary.pass_pitch_settle;
summary.png = string(png);
end

function value = maxNoninertialAccel(state, rocket)
omegaEarth = rocket.earth_rate * [0; cos(rocket.latitude); sin(rocket.latitude)];
rOrigin = [0; 0; rocket.earth_radius];
value = 0;
for i = 1:size(state,1)
    pos = state(i,1:3).';
    vel = state(i,4:6).';
    rLocal = [pos(1); pos(2); rocket.earth_radius + pos(3)];
    aCoriolis = -2 * cross(omegaEarth, vel);
    aCentrifugal = -cross(omegaEarth, cross(omegaEarth, rLocal)) + ...
        cross(omegaEarth, cross(omegaEarth, rOrigin));
    value = max(value, norm(aCoriolis + aCentrifugal));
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
