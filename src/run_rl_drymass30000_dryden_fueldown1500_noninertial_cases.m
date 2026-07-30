function T = run_rl_drymass30000_dryden_fueldown1500_noninertial_cases(solverMode, makePlot)
%RUN_RL_DRYMASS30000_DRYDEN_FUELDOWN1500_NONINERTIAL_CASES Run non-inertial cases 1-6.

if nargin < 1
    solverMode = "saved";
end
if nargin < 2
    makePlot = false;
end

caseIds = 1:6;
rows = cell(numel(caseIds),1);
for k = 1:numel(caseIds)
    rows{k} = run_rl_drymass30000_dryden_fueldown1500_noninertial_case(caseIds(k), solverMode, makePlot);
end

T = struct2table([rows{:}]);
writetable(T, 'rocket_landing_drymass30000_dryden_fueldown1500_noninertial_all_cases_summary.csv');
save('rocket_landing_drymass30000_dryden_fueldown1500_noninertial_all_cases_summary.mat', 'T', 'rows');
disp(T);
end

function summary = summarizeCase(simOut, png, rocket)
stateTs = simOut.get('state_ts');
ctrlTs = simOut.get('ctrl_ts');
propTs = simOut.get('propulsion_ts');
[t, state] = tsToMatrix(stateTs, 22);
[tc, ctrl] = tsToMatrix(ctrlTs, 16);
[tp, prop] = tsToMatrix(propTs, 10);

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
summary.pass_v = abs(final(6)) < rocket.v_land_limit;
summary.pass_xy = hypot(final(1), final(2)) < rocket.xy_land_limit;
summary.pass_pitch_overshoot = overshoot < rocket.pitch_overshoot_limit_pct;
summary.pass_pitch_settle = settle < rocket.pitch_settle_limit_s;
summary.pass_all = summary.pass_v && summary.pass_xy && ...
    summary.pass_pitch_overshoot && summary.pass_pitch_settle;
summary.png = string(png);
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
