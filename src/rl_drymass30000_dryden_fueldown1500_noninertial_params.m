function rocket = rl_drymass30000_dryden_fueldown1500_noninertial_params(caseId)
%RL_DRYMASS30000_DRYDEN_FUELDOWN1500_NONINERTIAL_PARAMS Fuel-down-1500 parameters for dry-mass 6DOF model.

if nargin < 1
    caseId = 6;
end

rocket.case_id = caseId;
rocket.case_names = {'case1_original_standard_adaptive_no_wind_bypass', ...
    'case2_original_complex_adaptive_wind_actuator', ...
    'case3_fixed_pid_no_wind_actuator', ...
    'case4_fixed_pid_wind_actuator', ...
    'case5_adaptive_pid_no_wind_actuator', ...
    'case6_adaptive_pid_wind_actuator'};
rocket.case_name = rocket.case_names{caseId};
rocket.stop_time = 100;
rocket.max_step = 0.01;

rocket.dry_mass = 30000;        % kg, Falcon 9-like equivalent dry mass
rocket.fuel0 = 300;             % kg, original strict baseline
rocket.m0 = rocket.dry_mass + rocket.fuel0;
rocket.Isp = 280;               % s
rocket.g0 = 9.80665;            % m/s^2

% Rotating local-level frame settings.  The latitude is chosen as a
% Falcon-9-like launch/landing latitude for an engineering-equivalent model.
rocket.noninertial_enable = 1;
rocket.noninertial_scale = 0.20;   % engineering-equivalent correction for the simplified local frame
rocket.earth_rate = 7.2921159e-5;  % rad/s
rocket.latitude = deg2rad(28.5);   % rad
rocket.earth_radius = 6378137;     % m

rocket.Tmax = 300e3;            % N, original single-engine baseline
rocket.Tmin = 0;                % N
rocket.thrust_tau = 0.01;       % s, nearly bypassed in case 1
rocket.wind_enable = 0;
rocket.actuator_bypass = 1;
rocket.controller_mode = 1;     % 1 adaptive PID, 0 fixed PID

rocket.h0 = 10000;              % m
rocket.x0 = 15000;              % m
rocket.y0 = 0;                  % m
rocket.vx0 = -300;              % m/s
rocket.vy0 = 0;                 % m/s
rocket.vz0 = -250;              % m/s, altitude positive upward
rocket.pitch0 = deg2rad(45);    % rad, pitch angle from vertical
rocket.roll0 = 0;
rocket.yaw0 = 0;
rocket.pqr0 = [0 0 0];

rocket.length = 35;             % m
rocket.radius = 1.85;           % m
rocket.Larm = 0.5 * rocket.length;
rocket.CdA = 8.0;               % m^2 equivalent drag area

rocket.rho0 = 1.225;
rocket.scale_height = 8500;

% Mean wind and Dryden turbulence settings for the upgraded environment model.
rocket.wind_ref_alt = 10000;        % m
rocket.mean_wind_ref = 8.0;         % m/s at wind_ref_alt
rocket.mean_wind_exp = 0.18;        % power-law wind shear exponent
rocket.mean_crosswind_ref = 0.35;   % m/s weak lateral shear component
rocket.dryden_Vref = 150;           % m/s shaping airspeed used in filters
rocket.dryden_Lu = 200;             % m
rocket.dryden_Lv = 200;             % m
rocket.dryden_Lw = 80;              % m
rocket.dryden_sigma_u = 4.0;        % m/s
rocket.dryden_sigma_v = 0.60;       % m/s
rocket.dryden_sigma_w = 2.0;        % m/s
rocket.wind_sample_time = 0.10;     % s
rocket.aero_Sref = pi * rocket.radius^2;
rocket.aero_CdA = rocket.CdA;
rocket.aero_CNa = 0.18;
rocket.aero_CYb = 0.14;
rocket.aero_Cma = 0.006;
rocket.aero_Cnb = 0.004;
rocket.aero_cp_offset = 0.18 * rocket.length;

rocket.tvc_max = deg2rad(30);   % effective thrust-vector angle limit
rocket.tvc_wn = 18;             % rad/s
rocket.tvc_zeta = 0.85;
rocket.tvc_rate_limit = deg2rad(70);

rocket.traj_tf = 95;            % s, tuned soft-landing duration
rocket.h_final = -1.0;
rocket.x_final = 23;
rocket.vz_final = -1.0;
rocket.vx_final = 0;

rocket.Kpx = 0.0025;
rocket.Kdx = 0.650;
rocket.Kpz = 0.0025;
rocket.Kdz = 0.650;
rocket.Katt = 4.00;
rocket.Krate = 6.00;

rocket.pitch_overshoot_limit_pct = 15;
rocket.pitch_settle_limit_s = 30;
rocket.v_land_limit = 2;
rocket.xy_land_limit = 10;

if caseId == 2
    rocket.thrust_tau = 0.25;
    rocket.wind_enable = 1;
    rocket.actuator_bypass = 0;
end

if caseId == 3
    rocket.fuel0 = 15000;
    rocket.Tmax = 900e3;
    rocket.thrust_tau = 0.20;
    rocket.wind_enable = 0;
    rocket.actuator_bypass = 0;
    rocket.controller_mode = 0;
    rocket.Kpx = 0.0011;
    rocket.Kdx = 0.240;
    rocket.Kpz = 0.0011;
    rocket.Kdz = 0.240;
end

if caseId == 4
    rocket.fuel0 = 15000;
    rocket.Tmax = 900e3;
    rocket.thrust_tau = 0.20;
    rocket.wind_enable = 1;
    rocket.actuator_bypass = 0;
    rocket.controller_mode = 0;
    rocket.Kpx = 0.0011;
    rocket.Kdx = 0.240;
    rocket.Kpz = 0.0011;
    rocket.Kdz = 0.240;
end

if caseId == 5
    rocket.fuel0 = 15300;
    rocket.Tmax = 900e3;
    rocket.thrust_tau = 0.16;
    rocket.wind_enable = 0;
    rocket.actuator_bypass = 0;
    rocket.controller_mode = 1;
end

if caseId == 6
    rocket.fuel0 = 15300;
    rocket.Tmax = 950e3;
    rocket.thrust_tau = 0.16;
    rocket.wind_enable = 1;
    rocket.actuator_bypass = 0;
    rocket.controller_mode = 1;
end

rocket.dry_mass = 30000;
rocket.m0 = rocket.dry_mass + rocket.fuel0;
[rocket.J_full, rocket.J_dry] = estimateRocketInertia(rocket, rocket.m0, rocket.dry_mass);
end

function [Jfull, Jdry] = estimateRocketInertia(rocket, mFull, mDry)
r = rocket.radius;
L = rocket.length;
Jfull = [0.5*mFull*r^2, (1/12)*mFull*(3*r^2 + L^2), ...
    (1/12)*mFull*(3*r^2 + L^2)];
Jdry = [0.5*mDry*r^2, (1/12)*mDry*(3*r^2 + L^2), ...
    (1/12)*mDry*(3*r^2 + L^2)];
end
