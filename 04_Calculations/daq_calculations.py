#!/usr/bin/env python3
"""xTerra Telemetry DAQ PCB — Engineering Calculations & Error Budget."""

import math

K_BOLTZMANN = 1.380649e-23  # J/K
T_REF_K = 298.15            # 25.0 degC in Kelvin


def rss(values):
    """Return Root-Sum-of-Squares combination of independent error sources."""
    return math.sqrt(sum(v * v for v in values))


def header(title):
    print("\n" + "=" * 88)
    print(title)
    print("=" * 88)


def analyze_current_channel():
    """Analyze current sensing channel (Shunt -> INA241A3 -> MPMT -> OPA2328 -> AD7380)."""
    header("1. CURRENT SENSING CHANNEL (Ch A: Shunt -> INA241A3 -> MPMT -> OPA2328 -> AD7380)")

    R_shunt = 0.3e-3
    R_shunt_tol = 0.01
    R_shunt_tcr = 20e-6
    R_thi_shunt = 5.0
    P_shunt_70C = 11.0
    P_shunt_100C = 5.0

    G_ina = 50.0
    V_ref5020 = 2.048
    V_ina_zero = V_ref5020 / 2.0

    k_R3 = 0.5
    R_th_A = 2500.0
    C1 = 270e-12
    C_par_A = 4.0e-12

    k_R2 = 0.25
    V_Am = k_R2 * V_ref5020

    R_adc_in = 49.9
    C_adc_eff = 68e-12 + 2.0 * 330e-12

    V_ref_adc = 2.5
    N_bits = 16
    V_fs_diff = 2.0 * V_ref_adc
    lsb_V = V_fs_diff / (2 ** N_bits)

    S_I = k_R3 * G_ina * R_shunt
    lsb_I = lsb_V / S_I

    I_max_ina = (4.8 - V_ina_zero) / (G_ina * R_shunt)
    I_min_ina = (0.02 - V_ina_zero) / (G_ina * R_shunt)
    I_max_adc = (V_ref_adc - V_Am) / S_I
    I_min_adc = (0.0 - V_Am) / S_I

    print(f"Transfer Function : V_diff,A = {S_I*1e3:.3f} mV/A * I   (A- = {V_Am:.3f} V, A+(0A) = {V_Am:.3f} V)")
    print(f"ADC LSB           : {lsb_V*1e6:.3f} uV/LSB  =>  Current Resolution = {lsb_I*1e3:.3f} mA/LSB")
    print(f"Linear Range      : {max(I_min_ina, I_min_adc):.1f} A  to  +{min(I_max_ina, I_max_adc):.1f} A")
    print(f"  At I = +160 A   : V_shunt = {160*R_shunt*1e3:.1f} mV, V_INA = {V_ina_zero+160*G_ina*R_shunt:.3f} V, "
          f"A+ = {V_Am+160*S_I:.3f} V, V_diff = +{160*S_I:.3f} V")
    print(f"  At I = +200 A   : V_shunt = {200*R_shunt*1e3:.1f} mV, V_INA = {V_ina_zero+200*G_ina*R_shunt:.3f} V, "
          f"A+ = {V_Am+200*S_I:.3f} V, V_diff = +{200*S_I:.3f} V")

    fc_A_nom = 1.0 / (2.0 * math.pi * R_th_A * C1)
    fc_A_par = 1.0 / (2.0 * math.pi * R_th_A * (C1 + C_par_A))
    fc_adc_rc = 1.0 / (2.0 * math.pi * R_adc_in * C_adc_eff)
    fc_A_casc = 1.0 / math.sqrt((1.0 / fc_A_nom) ** 2 + (1.0 / fc_adc_rc) ** 2)
    tau_A = 1.0 / (2.0 * math.pi * fc_A_nom)
    tr_A = math.log(9.0) * tau_A
    ts_01pct_A = math.log(1000.0) * tau_A
    print(f"\nAnalog Bandwidth  : f_-3dB(R3||C1) = {fc_A_nom/1e3:.2f} kHz "
          f"(with 4 pF par: {fc_A_par/1e3:.2f} kHz; cascaded w/ ADC RC {fc_adc_rc/1e6:.2f} MHz: {fc_A_casc/1e3:.2f} kHz)")
    print(f"Transient Response: tau = {tau_A*1e6:.3f} us | 10-90% t_r = {tr_A*1e6:.2f} us | "
          f"0.1% settle = {ts_01pct_A*1e6:.2f} us | 10 us pulse error = {math.exp(-10e-6/tau_A)*100:.5f}%")

    print("\nShunt Power Dissipation & Self-Heating (R_shunt = 0.3 mOhm, R_thi = 5 K/W):")
    print(f"  {'I (A)':>7} | {'P (W)':>7} | {'dT_int (K)':>10} | {'TCR Drift (%)':>13} | {'Status'}")
    for I_test in [50, 100, 140, 160, 200]:
        P = I_test * I_test * R_shunt
        dT_int = P * R_thi_shunt
        tcr_pct = R_shunt_tcr * dT_int * 100.0
        status = "Continuous OK (<=5W)" if P <= P_shunt_100C else (
                 "Continuous @ T_term<=70C" if P <= P_shunt_70C else "Pulsed / Peak only (>11W)")
        print(f"  {I_test:7.0f} | {P:7.2f} | {dT_int:10.2f} | {tcr_pct:12.4f}% | {status}")

    enbw_A = (math.pi / 2.0) * fc_A_nom
    enbw_adc_rc = (math.pi / 2.0) * fc_adc_rc
    vn_ina = (39e-9 * G_ina * k_R3) * math.sqrt(enbw_A)
    vn_R3 = math.sqrt(4.0 * K_BOLTZMANN * T_REF_K * R_th_A * enbw_A)
    vn_R54 = math.sqrt(4.0 * K_BOLTZMANN * T_REF_K * 1000.0 * enbw_adc_rc)
    vn_opa = math.sqrt(2.0) * 6.1e-9 * math.sqrt(enbw_adc_rc)
    V_fs_rms = V_ref_adc / math.sqrt(2.0)
    vn_adc_typ = V_fs_rms / (10.0 ** (91.1 / 20.0))
    vn_adc_max = V_fs_rms / (10.0 ** (88.5 / 20.0))
    vn_tot_A = rss([vn_ina, vn_R3, vn_R54, vn_opa, vn_adc_typ])
    in_tot_A = vn_tot_A / S_I
    snr_fs_A = 20.0 * math.log10(V_fs_rms / vn_tot_A)
    enob_fs_A = (snr_fs_A - 1.76) / 6.02

    print(f"\nNoise Analysis (Full Analog Bandwidth, ENBW = {enbw_A/1e3:.1f} kHz):")
    print(f"  INA241A3 (39 nV/rtHz RTI) : {vn_ina*1e6:6.2f} uVrms ({vn_ina/S_I*1e3:6.2f} mArms)")
    print(f"  R3 (2.5 kOhm thermal)     : {vn_R3*1e6:6.2f} uVrms")
    print(f"  R54 (1 kOhm) + U7/U8 OPA  : {rss([vn_R54, vn_opa])*1e6:6.2f} uVrms")
    print(f"  AD7380 (SNR 91.1 dB typ)  : {vn_adc_typ*1e6:6.2f} uVrms (min 88.5 dB: {vn_adc_max*1e6:.2f} uVrms)")
    print(f"  TOTAL Wideband RMS Noise  : {vn_tot_A*1e6:6.2f} uVrms => {in_tot_A*1e3:6.2f} mArms "
          f"({in_tot_A/160*100:.4f}% of 160 A)")
    print(f"  Wideband SNR / ENOB (FS)  : {snr_fs_A:.2f} dB / {enob_fs_A:.2f} bits "
          f"(6.6x peak-to-peak: {6.6*in_tot_A:.3f} App)")

    dT_amb = 25.0
    g_shunt_init = R_shunt_tol
    g_ina_init = 0.0001
    g_R3_init = (1.0 - k_R3) * 0.0005
    g_adcref_init = 2.0e-3 / 2.5
    g_adcgain_init = 0.00015

    g_ina_drift = 1e-6 * dT_amb
    g_R3_drift = (1.0 - k_R3) * 2e-6 * dT_amb
    g_adcref_drift = 10e-6 * dT_amb
    g_adcgain_drift = 11e-6 * dT_amb
    g_ina_inl = 0.00001
    g_cal_std = 0.0002

    o_ina_init = 10e-6 * G_ina * k_R3
    o_ina_refdiv = 0.5 * V_ina_zero * 0.0001
    o_R3_off = V_Am * (1.0 - k_R3) * 0.0005
    o_R2_off = V_Am * (1.0 - k_R2) * 0.0005
    o_u7_init = 50e-6
    o_u8_init = 50e-6
    o_adc_zero_init = 200e-6
    o_d5_lkg_25 = 5e-9 * R_th_A

    o_ina_drift = 100e-9 * dT_amb * G_ina * k_R3
    o_ina_cmrr = (100.0 / (10.0 ** (150.0 / 20.0))) * G_ina * k_R3
    o_R3_drift = V_Am * (1.0 - k_R3) * 2e-6 * dT_amb
    o_R2_drift = V_Am * (1.0 - k_R2) * 2e-6 * dT_amb
    o_u7_drift = 1.0e-6 * dT_amb
    o_u8_drift = 1.0e-6 * dT_amb
    o_adc_zero_drift = 2.0e-6 * dT_amb
    o_d5_lkg_50 = 15e-9 * R_th_A
    o_adc_inl = 2.0 * lsb_V

    print(f"\nDC Accuracy Budget (Max Datasheet Specs, dT_amb = +/-{dT_amb:.0f} degC + Shunt Self-Heating):")
    print(f"  {'I (A)':>6} | {'Uncal RSS':>15} | {'Uncal WC':>15} | {'Cal RSS':>15} | {'Cal WC':>15}")
    cal_results = {}
    for I_pt in [10, 50, 100, 140, 160, 200]:
        dT_self = (I_pt * I_pt * R_shunt) * R_thi_shunt
        g_shunt_drift = R_shunt_tcr * (dT_amb + dT_self)

        gain_uncal_list = [g_shunt_init, g_ina_init, g_R3_init, g_adcref_init, g_adcgain_init,
                           g_shunt_drift, g_ina_drift, g_R3_drift, g_adcref_drift, g_adcgain_drift, g_ina_inl]
        off_uncal_list = [o_ina_init, o_ina_refdiv, o_R3_off, o_R2_off, o_u7_init, o_u8_init,
                          o_adc_zero_init, o_d5_lkg_25, o_ina_drift, o_ina_cmrr, o_R3_drift,
                          o_R2_drift, o_u7_drift, o_u8_drift, o_adc_zero_drift, o_d5_lkg_50, o_adc_inl]

        err_I_uncal_rss = rss([g * I_pt for g in gain_uncal_list] + [o / S_I for o in off_uncal_list])
        err_I_uncal_wc = sum(g * I_pt for g in gain_uncal_list) + sum(o / S_I for o in off_uncal_list)

        gain_cal_list = [g_shunt_drift, g_ina_drift, g_R3_drift, g_adcref_drift, g_adcgain_drift, g_ina_inl, g_cal_std]
        off_cal_list = [o_ina_drift, o_ina_cmrr, o_R3_drift, o_R2_drift, o_u7_drift, o_u8_drift,
                        o_adc_zero_drift, o_d5_lkg_50, o_adc_inl]

        err_I_cal_rss = rss([g * I_pt for g in gain_cal_list] + [o / S_I for o in off_cal_list])
        err_I_cal_wc = sum(g * I_pt for g in gain_cal_list) + sum(o / S_I for o in off_cal_list)
        cal_results[I_pt] = (err_I_uncal_rss, err_I_uncal_wc, err_I_cal_rss, err_I_cal_wc)

        print(f"  {I_pt:6.0f} | {err_I_uncal_rss:6.3f}A ({err_I_uncal_rss/I_pt*100:5.2f}%) | "
              f"{err_I_uncal_wc:6.3f}A ({err_I_uncal_wc/I_pt*100:5.2f}%) | "
              f"{err_I_cal_rss:6.3f}A ({err_I_cal_rss/I_pt*100:5.3f}%) | "
              f"{err_I_cal_wc:6.3f}A ({err_I_cal_wc/I_pt*100:5.3f}%)")

    return {"tau_A": tau_A, "fc_A": fc_A_nom, "cal_results": cal_results, "in_tot_A": in_tot_A}


def analyze_voltage_channel():
    """Analyze bus voltage sensing channel (R8/R9/R10 -> C8 -> OPA2328 -> AD7380)."""
    header("2. VOLTAGE SENSING CHANNEL (Ch B: R8/R9/R10 -> C8 -> OPA2328 -> AD7380)")

    R8 = 243e3
    R9 = 243e3
    R_top = R8 + R9
    R10 = 10e3
    k_V = R10 / (R_top + R10)
    R_th_V = (R_top * R10) / (R_top + R10)
    C8 = 75e-12
    C_par_V = 4.0e-12

    V_ref5020 = 2.048
    V_Bm = 0.25 * V_ref5020
    V_ref_adc = 2.5
    lsb_V = (2.0 * V_ref_adc) / 65536.0
    lsb_Vbus = lsb_V / k_V
    Vbus_max_adc = V_ref_adc / k_V

    print(f"Transfer Function : V_diff,B = {k_V*1e3:.4f} mV/V * V_bus - {V_Bm:.3f} V")
    print(f"ADC LSB           : {lsb_V*1e6:.3f} uV/LSB  =>  Bus Resolution = {lsb_Vbus*1e3:.3f} mV/LSB")
    print(f"Linear Range      : 0.0 V to {Vbus_max_adc:.1f} V (Headroom above 100 V = +{Vbus_max_adc-100:.1f} V)")
    print(f"  At V_bus =   0 V: B+ = 0.000 V, B- = {V_Bm:.3f} V, V_diff = -{V_Bm:.3f} V, V_CM = {V_Bm/2:.3f} V (>0.2V OK)")
    print(f"  At V_bus = 100 V: B+ = {100*k_V:.4f} V, B- = {V_Bm:.3f} V, V_diff = +{100*k_V-V_Bm:.4f} V, V_CM = {(100*k_V+V_Bm)/2:.3f} V")

    I_div_100 = 100.0 / (R_top + R10)
    V_each_R = I_div_100 * R8
    P_each_R = I_div_100 * I_div_100 * R8
    V_clamp_smcj = 177.0
    I_surge_div = V_clamp_smcj / (R_top + R10)
    print("\nComponent Stress @ 100 V Bus (TNPW0805 e3: U_max = 150 V, P_70 = 140 mW):")
    print(f"  Divider Current : {I_div_100*1e6:.2f} uA  (Total P = {100*I_div_100*1e3:.2f} mW)")
    print(f"  Per 243k (R8,R9): V = {V_each_R:.2f} V (3.1x margin) | P = {P_each_R*1e3:.2f} mW (14.2x margin)")
    print(f"  During SMCJ110CA 177V clamp: V(R8,R9) = {V_clamp_smcj*R8/(R_top+R10):.1f} V (<150V OK), "
          f"I_clamp into D2 = {I_surge_div*1e3:.3f} mA (BAV199 max 215 mA OK)")

    fc_V_nom = 1.0 / (2.0 * math.pi * R_th_V * C8)
    fc_V_par = 1.0 / (2.0 * math.pi * R_th_V * (C8 + C_par_V))
    tau_V = 1.0 / (2.0 * math.pi * fc_V_nom)
    tr_V = math.log(9.0) * tau_V
    ts_01pct_V = math.log(1000.0) * tau_V
    print(f"\nAnalog Bandwidth  : f_-3dB(R_th||C8) = {fc_V_nom/1e3:.2f} kHz (with 4 pF par: {fc_V_par/1e3:.2f} kHz)")
    print(f"Transient Response: tau = {tau_V*1e6:.3f} us | 10-90% t_r = {tr_V*1e6:.2f} us | "
          f"0.1% settle = {ts_01pct_V*1e6:.2f} us | 10 us pulse error = {math.exp(-10e-6/tau_V)*100:.5f}%")

    enbw_V = (math.pi / 2.0) * fc_V_nom
    fc_adc_rc = 1.0 / (2.0 * math.pi * 49.9 * (68e-12 + 2.0 * 330e-12))
    enbw_adc_rc = (math.pi / 2.0) * fc_adc_rc
    vn_Rth = math.sqrt(4.0 * K_BOLTZMANN * T_REF_K * R_th_V * enbw_V)
    vn_R20 = math.sqrt(4.0 * K_BOLTZMANN * T_REF_K * 1000.0 * enbw_adc_rc)
    vn_opa = math.sqrt(2.0) * 6.1e-9 * math.sqrt(enbw_adc_rc)
    V_fs_rms = V_ref_adc / math.sqrt(2.0)
    vn_adc_typ = V_fs_rms / (10.0 ** (91.1 / 20.0))
    vn_tot_V = rss([vn_Rth, vn_R20, vn_opa, vn_adc_typ])
    vbus_noise = vn_tot_V / k_V
    snr_fs_V = 20.0 * math.log10(V_fs_rms / vn_tot_V)
    enob_fs_V = (snr_fs_V - 1.76) / 6.02

    print(f"\nNoise Analysis (Full Analog Bandwidth, ENBW = {enbw_V/1e3:.1f} kHz):")
    print(f"  R_th (9.8 kOhm thermal)   : {vn_Rth*1e6:6.2f} uVrms")
    print(f"  R20 (1 kOhm) + U9/U10 OPA : {rss([vn_R20, vn_opa])*1e6:6.2f} uVrms")
    print(f"  AD7380 (SNR 91.1 dB typ)  : {vn_adc_typ*1e6:6.2f} uVrms")
    print(f"  TOTAL Wideband RMS Noise  : {vn_tot_V*1e6:6.2f} uVrms => {vbus_noise*1e3:6.2f} mVrms on bus "
          f"({vbus_noise/100*100:.4f}% of 100 V)")
    print(f"  Wideband SNR / ENOB (FS)  : {snr_fs_V:.2f} dB / {enob_fs_V:.2f} bits")

    dT_amb = 25.0
    s_R10 = 1.0 - k_V
    s_R8 = 0.5 * (1.0 - k_V)
    s_R9 = 0.5 * (1.0 - k_V)

    g_R10_init = s_R10 * 0.001
    g_R8_init = s_R8 * 0.001
    g_R9_init = s_R9 * 0.001
    g_adcref_init = 2.0e-3 / 2.5
    g_adcgain_init = 0.00015

    g_R10_drift = s_R10 * 25e-6 * dT_amb
    g_R8_drift = s_R8 * 25e-6 * dT_amb
    g_R9_drift = s_R9 * 25e-6 * dT_amb
    g_adcref_drift = 10e-6 * dT_amb
    g_adcgain_drift = 11e-6 * dT_amb
    g_cal_std = 0.00003

    o_ref5020_init = V_Bm * 0.0005
    o_R2_init = V_Bm * 0.75 * 0.0005
    o_u8_init = 50e-6
    o_u9_init = 50e-6
    o_u10_init = 50e-6
    o_adc_zero_init = 200e-6
    o_d2_lkg_25 = 5e-9 * R_th_V

    o_ref5020_drift = V_Bm * 5e-6 * dT_amb
    o_R2_drift = V_Bm * 0.75 * 2e-6 * dT_amb
    o_u8_drift = 1.0e-6 * dT_amb
    o_u9_drift = 1.0e-6 * dT_amb
    o_u10_drift = 1.0e-6 * dT_amb
    o_adc_zero_drift = 2.0e-6 * dT_amb
    o_d2_lkg_50 = 15e-9 * R_th_V
    o_adc_inl = 2.0 * lsb_V

    gain_uncal = [g_R10_init, g_R8_init, g_R9_init, g_adcref_init, g_adcgain_init,
                  g_R10_drift, g_R8_drift, g_R9_drift, g_adcref_drift, g_adcgain_drift]
    off_uncal = [o_ref5020_init, o_R2_init, o_u8_init, o_u9_init, o_u10_init, o_adc_zero_init, o_d2_lkg_25,
                 o_ref5020_drift, o_R2_drift, o_u8_drift, o_u9_drift, o_u10_drift, o_adc_zero_drift, o_d2_lkg_50, o_adc_inl]

    gain_cal = [g_R10_drift, g_R8_drift, g_R9_drift, g_adcref_drift, g_adcgain_drift, g_cal_std]
    off_cal = [o_ref5020_drift, o_R2_drift, o_u8_drift, o_u9_drift, o_u10_drift, o_adc_zero_drift, o_d2_lkg_50, o_adc_inl]

    print(f"\nDC Accuracy Budget (Max Datasheet Specs, dT_amb = +/-{dT_amb:.0f} degC):")
    print(f"  {'Vbus':>6} | {'Uncal RSS':>16} | {'Uncal WC':>16} | {'Cal RSS':>16} | {'Cal WC':>16}")
    cal_results = {}
    for V_pt in [12, 48, 72, 100]:
        eu_rss = rss([g * V_pt for g in gain_uncal] + [o / k_V for o in off_uncal])
        eu_wc = sum(g * V_pt for g in gain_uncal) + sum(o / k_V for o in off_uncal)
        ec_rss = rss([g * V_pt for g in gain_cal] + [o / k_V for o in off_cal])
        ec_wc = sum(g * V_pt for g in gain_cal) + sum(o / k_V for o in off_cal)
        cal_results[V_pt] = (eu_rss, eu_wc, ec_rss, ec_wc)
        print(f"  {V_pt:5.0f}V | {eu_rss*1e3:6.1f}mV ({eu_rss/V_pt*100:5.3f}%) | "
              f"{eu_wc*1e3:6.1f}mV ({eu_wc/V_pt*100:5.3f}%) | "
              f"{ec_rss*1e3:6.1f}mV ({ec_rss/V_pt*100:5.3f}%) | "
              f"{ec_wc*1e3:6.1f}mV ({ec_wc/V_pt*100:5.3f}%)")

    return {"tau_V": tau_V, "fc_V": fc_V_nom, "cal_results": cal_results, "vbus_noise": vbus_noise}


def analyze_power_calc(res_I, res_V):
    """Analyze instantaneous power error and V/I channel-to-channel skew."""
    header("3. INSTANTANEOUS POWER (P = V * I) & CHANNEL-TO-CHANNEL SKEW")
    V_op, I_op = 100.0, 160.0
    P_op = V_op * I_op
    eu_I_rss, eu_I_wc, ec_I_rss, ec_I_wc = res_I["cal_results"][160]
    eu_V_rss, eu_V_wc, ec_V_rss, ec_V_wc = res_V["cal_results"][100]

    p_uncal_rss = rss([eu_I_rss / I_op, eu_V_rss / V_op])
    p_uncal_wc = eu_I_wc / I_op + eu_V_wc / V_op
    p_cal_rss = rss([ec_I_rss / I_op, ec_V_rss / V_op])
    p_cal_wc = ec_I_wc / I_op + ec_V_wc / V_op

    dt_rc = abs(res_V["tau_V"] - res_I["tau_A"])
    dt_adc = 100e-12
    dt_tot = dt_rc + dt_adc
    phase_err_100k = 360.0 * 100e3 * dt_tot

    print(f"Operating Point   : V = {V_op:.0f} V, I = {I_op:.0f} A => P = {P_op/1e3:.2f} kW")
    print(f"Uncalibrated Error: RSS = +/-{p_uncal_rss*100:.3f}% (+/-{p_uncal_rss*P_op:.1f} W) | "
          f"WC = +/-{p_uncal_wc*100:.3f}% (+/-{p_uncal_wc*P_op:.1f} W)")
    print(f"Calibrated Error  : RSS = +/-{p_cal_rss*100:.3f}% (+/-{p_cal_rss*P_op:.1f} W) | "
          f"WC = +/-{p_cal_wc*100:.3f}% (+/-{p_cal_wc*P_op:.1f} W)")
    print(f"Channel Skew      : AD7380 aperture match = 0.1 ns max | RC delay mismatch |tau_V - tau_I| = {dt_rc*1e9:.1f} ns")
    print(f"                    Total skew = {dt_tot*1e9:.1f} ns ({dt_tot/10e-6*100:.2f}% of 10 us pulse; {phase_err_100k:.2f} deg @ 100 kHz)")


def analyze_temperature_channels():
    """Analyze 32-channel NTC temperature sensing with ADG726 and STM32H723 ADC."""
    header("4. TEMPERATURE SENSING (32x TEWA TT4-G10KC3-T200-1500 + 2.7k + ADG726 + STM32H723)")

    R25 = 10000.0
    R25_tol = 0.01
    B_val = 3977.0
    B_tol = 0.01
    T0 = 298.15

    V_dd = 3.3
    R_pu = 2700.0
    R_pu_tol = 0.001
    R_pu_tcr = 25e-6
    C_filt = 100e-9

    R_on_max = 12.0
    I_lkg_mux = 2.5e-9

    N_adc = 65536.0
    lsb_adc = V_dd / N_adc
    ET_lsb = 10.0
    EL_lsb = 10.0
    I_lkg_mcu = 250e-9
    I_lkg_tot = I_lkg_mux + I_lkg_mcu
    vn_adc_raw = (V_dd / (2.0 * math.sqrt(2.0))) / (10.0 ** (77.0 / 20.0))
    osr = 64
    vn_adc_osr = vn_adc_raw / math.sqrt(osr)

    delta_mounted = 5.0e-3
    dT_amb = 25.0

    print(f"Probe Model       : TEWA TT4-G10KC3-T200-1500 (R25 = 10 kOhm +/-1%, B25/85 = 3977 K +/-1%, -40..+200 C)")
    print(f"Ratiometric ADC   : V_DD = VREF+ = {V_dd:.1f} V (via FB2), LSB = {lsb_adc*1e6:.2f} uV, "
          f"64x OSR Noise = {vn_adc_osr*1e6:.1f} uVrms")
    print("Sampling Rate     : 16 mux steps x 2 parallel ADCs (ADC1/ADC2); at 64x OSR & 50 Hz/ch -> "
          "1.25 ms dwell/step (>> 10 us settling)")
    print()
    hdr = (f"  {'T(C)':>5} | {'R_ntc':>8} | {'V_adc':>6} | {'dV/dT':>9} | {'P_ntc':>7} | "
           f"{'dT_SH':>6} | {'Uncal RSS':>9} | {'Uncal WC':>8} | {'Cal RSS':>8} | {'Cal WC':>7}")
    print(hdr)
    print("  " + "-" * (len(hdr) - 2))

    for T_c in [-20, 0, 25, 60, 100, 150, 200]:
        T_k = T_c + 273.15
        R_ntc = R25 * math.exp(B_val * (1.0 / T_k - 1.0 / T0))
        V_adc = V_dd * R_ntc / (R_pu + R_ntc)
        dR_dT = -R_ntc * B_val / (T_k * T_k)
        dV_dT = V_dd * R_pu / ((R_pu + R_ntc) ** 2) * dR_dT
        abs_S = abs(dV_dT)

        I_ntc = V_dd / (R_pu + R_ntc)
        P_ntc = I_ntc * I_ntc * R_ntc
        dT_sh_mount = P_ntc / delta_mounted

        R_eq = (R_pu * R_ntc) / (R_pu + R_ntc)

        e_R25 = (T_k * T_k / B_val) * R25_tol
        e_Beta = (T_k * T_k) * abs(1.0 / T_k - 1.0 / T0) * B_tol
        e_Rpu_init = (T_k * T_k / B_val) * R_pu_tol
        e_Rpu_drift = (T_k * T_k / B_val) * (R_pu_tcr * dT_amb)
        e_lkg = (I_lkg_tot * (R_eq + R_on_max)) / abs_S
        e_adc_uncal = (ET_lsb * lsb_adc) / abs_S
        e_adc_inl = (EL_lsb * lsb_adc) / abs_S
        e_noise_3sig = (3.0 * vn_adc_osr) / abs_S
        e_cal_ref = 0.10

        uncal_terms = [e_R25, e_Beta, e_Rpu_init, e_Rpu_drift, e_lkg, e_adc_uncal, e_noise_3sig, dT_sh_mount]
        cal_terms = [e_Rpu_drift, e_lkg, e_adc_inl, e_noise_3sig, dT_sh_mount, e_cal_ref]

        u_rss = rss(uncal_terms)
        u_wc = sum(uncal_terms)
        c_rss = rss(cal_terms)
        c_wc = sum(cal_terms)

        r_str = f"{R_ntc/1e3:6.2f}k" if R_ntc >= 1000 else f"{R_ntc:6.1f}R"
        print(f"  {T_c:5d} | {r_str:>8} | {V_adc:5.3f}V | {dV_dT*1e3:7.2f}mV | {P_ntc*1e3:5.3f}mW | "
              f"{dT_sh_mount:5.2f}C | +/-{u_rss:5.2f}C | +/-{u_wc:4.2f}C | +/-{c_rss:4.2f}C | +/-{c_wc:4.2f}C")

    tau_samp = (R_on_max + 1500.0) * 4e-12
    print("\nADC Sampling & Charge Kickback Check:")
    print(f"  C_filt / C_ADC    = {C_filt/4e-12:.0f}x (100 nF vs 4 pF) => kickback droop = {4e-12/C_filt*100:.4f}%")
    print(f"  Sample-cap tau    = {tau_samp*1e9:.1f} ns => 16-bit (11.1 tau) settle = {11.1*tau_samp*1e9:.0f} ns "
          "(<< 64.5 ADC cycles = 1.6 us @ 40 MHz)")
    print("  Note on still-air : Worst-case self-heating at 60 C (1.01 mW) is 0.20 C mounted (5 mW/K) "
          "or 0.67 C in still air (1.5 mW/K).")


def analyze_interfaces():
    """Analyze CAN FD, USB 2.0 HS, Ethernet 100BASE-TX, and isolated SPI interfaces."""
    header("5. INTERFACES: CAN FD (8 Mbps), USB 2.0 HS (480 Mbps), ETHERNET, ISOLATED SPI")

    f_fdcan_clk = 80e6
    bitrate_data = 8e6
    t_bit_data = 1.0 / bitrate_data
    tq_per_bit = int(f_fdcan_clk / bitrate_data)
    t_loop_typ = 125e-9
    t_loop_max = 210e-9
    y2_ppm = 50.0
    df_can_arb_ppm = (16.0 / (2.0 * (13.0 * 80.0 - 16.0))) * 1e6

    print("A. Dual CAN FD (FDCAN1/FDCAN3 + 2x TCAN1044VDDFR):")
    print(f"   8 Mbps Data Phase : t_bit = {t_bit_data*1e9:.1f} ns | 80 MHz clk => {tq_per_bit} TQ/bit (12.5 ns/TQ), SP = 70% (7+3) or 80% (8+2)")
    print(f"   Loop Delay & TDC  : t_PROP(LOOP) = {t_loop_typ*1e9:.0f} ns typ / {t_loop_max*1e9:.0f} ns max > 125 ns bit time => Hardware TDC MANDATORY")
    print(f"   Clock Tolerance   : Y2 Abracon ASE = +/-{y2_ppm:.0f} ppm vs ISO 11898-1 limit (+/-{df_can_arb_ppm:.0f} ppm arb) => {df_can_arb_ppm/y2_ppm:.0f}x margin")
    print("   Bus Load Rating   : R_ID >= 40 kOhm (TCAN1044V) => supports >100 nodes; +/-58 V bus fault & +/-12 kV HBM ESD")

    y1_ppm = 50.0
    usb_limit_ppm = 500.0
    T_ulpi = 1.0 / 60e6
    t_ulpi_tx_setup_margin = T_ulpi - 9.0e-9 - 5.0e-9
    t_ulpi_tx_hold_margin = 1.5e-9 - 0.0
    t_ulpi_rx_setup_margin = T_ulpi - 3.5e-9 - 3.5e-9
    t_ulpi_rx_hold_margin = 1.0e-9 - 0.0

    bw_1msps_MBs = (1e6 * 4 + 32 * 100 * 2 + 2 * 100e3) / 1e6
    bw_2msps_MBs = (2e6 * 4 + 32 * 100 * 2 + 2 * 500e3) / 1e6
    usb_hs_practical_MBs = 35.0

    print("\nB. USB 2.0 High-Speed (USB_OTG_HS + USB3320C-EZK + Y1 24 MHz):")
    print(f"   Clock & Jitter    : Y1 = +/-{y1_ppm:.0f} ppm vs +/-{usb_limit_ppm:.0f} ppm USB 2.0 spec ({usb_limit_ppm/y1_ppm:.0f}x margin); "
          "jitter <5 ps rms (<< 1 ns pp limit)")
    print(f"   ULPI 60 MHz Timing: TX setup margin = +{t_ulpi_tx_setup_margin*1e9:.2f} ns, hold = +{t_ulpi_tx_hold_margin*1e9:.2f} ns | "
          f"RX setup margin = +{t_ulpi_rx_setup_margin*1e9:.2f} ns, hold = +{t_ulpi_rx_hold_margin*1e9:.2f} ns")
    print(f"   Throughput Margin : 1 MSPS = {bw_1msps_MBs:.2f} MB/s ({usb_hs_practical_MBs/bw_1msps_MBs:.1f}x margin) | "
          f"2 MSPS = {bw_2msps_MBs:.2f} MB/s ({usb_hs_practical_MBs/bw_2msps_MBs:.1f}x margin) vs ~35 MB/s Bulk HS")

    y3_ppm = 50.0
    eth_limit_ppm = 50.0
    T_rmii = 1.0 / 50e6
    t_rmii_rx_su = T_rmii - 14.0e-9 - 2.0e-9
    t_rmii_rx_ho = 3.0e-9 - 1.0e-9
    t_rmii_tx_su = T_rmii - 11.5e-9 - 4.0e-9
    t_rmii_tx_ho = 2.0e-9 - 2.0e-9
    print("\nC. Ethernet 100BASE-TX (LAN8742A + Y3 25 MHz + Amphenol RJMG1BD3B8K1ANR):")
    print(f"   Clock Tolerance   : Y3 = +/-{y3_ppm:.0f} ppm vs IEEE 802.3 +/-{eth_limit_ppm:.0f} ppm (0 ppm aging margin -> recommend +/-25 ppm variant)")
    print(f"   RMII 50 MHz Timing: RX setup = +{t_rmii_rx_su*1e9:.1f} ns, hold = +{t_rmii_rx_ho*1e9:.1f} ns | "
          f"TX setup = +{t_rmii_tx_su*1e9:.1f} ns, hold = +{t_rmii_tx_ho*1e9:.1f} ns")
    print(f"   Throughput Margin : ~11 MB/s UDP (100BASE-TX) supports 1 MSPS ({bw_1msps_MBs:.2f} MB/s, 2.6x) & 2 MSPS ({bw_2msps_MBs:.2f} MB/s, 1.2x)")

    t_iso_typ = 12.0e-9
    t_iso_max = 18.5e-9
    pwd_iso_max = 5.9e-9
    t_sdoh_min = 2.0e-9
    t_sdos_max = 5.5e-9
    t_su_mcu = 2.5e-9
    t_h_mcu = 1.0e-9

    t_rt_typ = 2.0 * t_iso_typ + 3.0e-9 + t_su_mcu
    t_rt_max = 2.0 * t_iso_max + t_sdos_max + t_su_mcu
    f_sclk_max_std = 1.0 / t_rt_max

    f_sclk_1m = 20.0e6
    T_sclk_1m = 1.0 / f_sclk_1m
    margin_1m = T_sclk_1m - t_rt_max
    f_samp_uncal_max = f_sclk_max_std / 17.0

    f_sclk_2m = 38.0e6
    T_sclk_2m = 1.0 / f_sclk_2m
    eye_width_2m = T_sclk_2m - (t_sdos_max - t_sdoh_min) - pwd_iso_max
    usable_eye_2m = eye_width_2m - (t_su_mcu + t_h_mcu)
    half_period_2m = 0.5 * T_sclk_2m

    print("\nD. Galvanic Isolation (ISO7763DBQ + UCC12050DVE) & Isolated SPI Timing (1 MSPS & 2 MSPS):")
    print("   Limiting Barrier  : ISO7763DBQ (SSOP-16): V_ISO = 3000 Vrms, V_IOWM = 400 Vrms / 566 Vdc, CPG/CLR > 3.7 mm")
    print("                       UCC12050DVE (SOIC-16W): V_ISO = 5000 Vrms, V_IOWM = 1200 Vrms, CPG/CLR > 8.0 mm")
    print("   100 V Bus Margin  : Working voltage = 5.66x (566 Vdc / 100 Vdc); CPG/CLR 3.7 mm > 2.8 mm IEC 62368-1 Reinforced")
    print("   CMTI Immunity     : ISO7763 = 85 kV/us min (100 typ); UCC12050 = 100 kV/us min (150 typ)")
    print("   AD7380 Pipelining : 1-cycle readback during conversion (t_CSH >= 10 ns; no 190 ns wait needed!)")
    print(f"   1.0 MSPS Standard : f_SCLK = {f_sclk_1m/1e6:.1f} MHz (20 clks = 1000 ns) | RT = {t_rt_typ*1e9:.1f} ns typ / {t_rt_max*1e9:.1f} ns max")
    print(f"                       Full-cycle capture margin = +{margin_1m*1e9:.2f} ns WC (max uncal rate = {f_samp_uncal_max/1e6:.2f} MSPS)")
    print(f"   2.0 MSPS Firmware : f_SCLK = {f_sclk_2m/1e6:.1f} MHz (T={T_sclk_2m*1e9:.2f} ns, 19 clks = 500.0 ns, ISO7763 rated 50 MHz/100 Mbps)")
    print(f"                       Valid data eye = {eye_width_2m*1e9:.2f} ns | Usable (eye - tsu - th) = {usable_eye_2m*1e9:.2f} ns > 0.5*T ({half_period_2m*1e9:.2f} ns)")
    print("                       => Auto-calibrated (CPHA in {0,1}, 17-bit shift) mathematically guarantees 2.000 MSPS across PVT!")


def analyze_power_and_thermals():
    """Analyze system power budget and IC junction temperatures."""
    header("6. COMPLETE SYSTEM POWER BUDGET & THERMAL ANALYSIS")

    iso_loads_3v3a = [
        ("U7-U10 (4x OPA2328DGKR, 8 amps)",   30.4, 40.0),
        ("U2 (AD7380 VCC + VLOGIC)",           9.0, 29.7),
        ("U13 (ISO7763DBQ Side 2, ~21 MHz)",   7.0, 10.5),
    ]
    I_3v3a_typ = sum(x[1] for x in iso_loads_3v3a)
    I_3v3a_max = sum(x[2] for x in iso_loads_3v3a)

    I_u19_in_typ = I_3v3a_typ + 0.025
    I_u19_in_max = I_3v3a_max + 0.050
    P_u19_typ = (5.0 - 3.3) * I_3v3a_typ * 1e-3
    P_u19_max = (5.0 - 3.3) * I_3v3a_max * 1e-3

    iso_loads_5va = [
        ("U1 (INA241A3xD)",                    2.5,  3.2),
        ("U6 (REF5020AD + R2 0.2mA)",          1.0,  1.45),
        ("U19 (TLV75533 input = +3.3VA)", I_u19_in_typ, I_u19_in_max),
    ]
    I_5va_typ = sum(x[1] for x in iso_loads_5va)
    I_5va_max = sum(x[2] for x in iso_loads_5va)
    P_5va_typ = 5.0 * I_5va_typ * 1e-3
    P_5va_max = 5.0 * I_5va_max * 1e-3

    eta_u15_typ = 0.50
    eta_u15_max = 0.59
    P_u15_in_typ = P_5va_typ / eta_u15_typ
    P_u15_in_max = P_5va_max / eta_u15_max
    I_u15_in_typ = P_u15_in_typ / 5.0 * 1e3
    I_u15_in_max = P_u15_in_max / 5.0 * 1e3
    P_u15_loss_typ = P_u15_in_typ - P_5va_typ
    P_u15_loss_max = P_u15_in_max - P_5va_max

    loads_3v3 = [
        ("U3 (STM32H723ZGI6 @ 550MHz VOS0)",  185.0, 250.0),
        ("U21 (LAN8742A + J5 MagJack + LEDs)", 45.0,  65.0),
        ("U14 (USB3320 VDD33 + VDDIO)",        17.0,  25.0),
        ("Y1, Y2, Y3 (3x Abracon ASE)",        13.2,  39.0),
        ("32x NTC Dividers (25C typ / 200C)",   8.3,  38.2),
        ("U13 (ISO7763DBQ Side 1, ~21 MHz)",    7.0,  10.5),
        ("U4, U5 (2x TCAN1044V VIO)",           0.25,  0.6),
        ("U20 (ADG726BSUZ)",                    0.01,  0.01),
    ]
    I_3v3_typ = sum(x[1] for x in loads_3v3)
    I_3v3_max = sum(x[2] for x in loads_3v3)
    P_3v3_typ = 3.3 * I_3v3_typ * 1e-3
    P_3v3_max = 3.3 * I_3v3_max * 1e-3

    eta_u17 = 0.90
    P_u17_in_typ = P_3v3_typ / eta_u17
    P_u17_in_max = P_3v3_max / eta_u17
    I_u17_in_typ = P_u17_in_typ / 5.0 * 1e3
    I_u17_in_max = P_u17_in_max / 5.0 * 1e3
    P_u17_loss_typ = P_u17_in_typ - P_3v3_typ
    P_u17_loss_max = P_u17_in_max - P_3v3_max

    I_1v8_typ = 29.4
    I_1v8_max = 40.0
    P_u18_loss_typ = (5.0 - 1.8) * I_1v8_typ * 1e-3
    P_u18_loss_max = (5.0 - 1.8) * I_1v8_max * 1e-3

    I_can_typ = 50.0
    I_can_max = 140.0

    I_5v_tot_typ = I_u17_in_typ + I_1v8_typ + I_can_typ + I_u15_in_typ
    I_5v_tot_max = I_u17_in_max + I_1v8_max + I_can_max + I_u15_in_max
    P_5v_tot_typ = 5.0 * I_5v_tot_typ * 1e-3
    P_5v_tot_max = 5.0 * I_5v_tot_max * 1e-3
    I_5v_no_eth_typ = I_5v_tot_typ - (3.3 * 40.0 / (5.0 * eta_u17))

    print("Isolated Domain (+5VA / +3.3VA via U15 UCC12050DVE, Rated 100 mA / 500 mW):")
    print(f"  +3.3VA Total      : {I_3v3a_typ:5.1f} mA typ (1 MSPS) | {I_3v3a_max:5.1f} mA max (4 MSPS)")
    print(f"  +5VA Total        : {I_5va_typ:5.1f} mA typ ({P_5va_typ*1e3:5.1f} mW, {P_5va_typ/0.5*100:.0f}% of 500mW) | "
          f"{I_5va_max:5.1f} mA max ({P_5va_max*1e3:5.1f} mW, {P_5va_max/0.5*100:.0f}% of 500mW)")
    print("  Optimization Note : U7-U10 use 4 half-populated dual OPA2328 (8 amps = 30.4 mA typ);")
    print(f"                      consolidating to 2 dual OPA2328 cuts +5VA load to {I_5va_typ-15.2:.1f} mA ({(I_5va_typ-15.2)*5:.0f} mW)!")

    print("\nLogic Domain (+3.3V via U17 TPS62162DSG, Rated 1000 mA):")
    print(f"  +3.3V Total       : {I_3v3_typ:5.1f} mA typ ({P_3v3_typ:.2f} W) | {I_3v3_max:5.1f} mA max ({P_3v3_max:.2f} W)")

    print("\nTotal +5V USB-C Bus Input:")
    print(f"  U17 Buck (+3.3V)  : {I_u17_in_typ:5.1f} mA typ | {I_u17_in_max:5.1f} mA max")
    print(f"  U18 LDO  (+1.8V)  : {I_1v8_typ:5.1f} mA typ | {I_1v8_max:5.1f} mA max")
    print(f"  U4,U5 CAN (+5V)   : {I_can_typ:5.1f} mA typ | {I_can_max:5.1f} mA max")
    print(f"  U15 Iso  (+5VA)   : {I_u15_in_typ:5.1f} mA typ | {I_u15_in_max:5.1f} mA max")
    print(f"  TOTAL +5V INPUT   : {I_5v_tot_typ:5.1f} mA typ ({P_5v_tot_typ:.2f} W) | "
          f"{I_5v_tot_max:5.1f} mA max ({P_5v_tot_max:.2f} W)")
    print(f"  USB-Only (No Eth) : {I_5v_no_eth_typ:5.1f} mA typ ({5.0*I_5v_no_eth_typ/1e3:.2f} W)  [< 500 mA USB 2.0 OK!]")

    T_A = 50.0
    thermals = [
        ("U3 STM32H723ZGI6 (UFBGA144)",   3.3 * 0.185,                 3.3 * 0.250,                36.0, 105.0),
        ("U15 UCC12050DVE (SOIC-16W)",    P_u15_loss_typ,              P_u15_loss_max,             63.8, 125.0),
        ("U17 TPS62162DSG (WSON-8)",      P_u17_loss_typ,              P_u17_loss_max,             61.8, 125.0),
        ("U18 TLV75518PDBV (SOT-23-5)",   P_u18_loss_typ,              P_u18_loss_max,             60.3, 125.0),
        ("U19 TLV75533PDBV (SOT-23-5)",   P_u19_typ,                   P_u19_max,                  60.3, 125.0),
        ("U14 USB3320C-EZK (QFN-32)",     3.3 * 0.017 + 1.8 * 0.0294,  3.3 * 0.025 + 1.8 * 0.04,   48.0, 125.0),
        ("U4/U5 TCAN1044V (each, SOT23)", 0.110,                       0.160,                     128.1, 150.0),
        ("U7-U10 OPA2328 (each, TSSOP8)", 3.3 * 0.0076,                3.3 * 0.010,               165.0, 150.0),
        ("U13 ISO7763DBQ (SSOP-16)",      3.3 * 0.014,                 3.3 * 0.021,                86.5, 150.0),
    ]
    print(f"\nIC Junction Temperatures @ T_A = {T_A:.0f} degC (Closed Enclosure):")
    print(f"  {'Component':<32} | {'P_typ':>7} | {'R_thJA':>6} | {'T_J(typ)':>8} | {'T_J(max)':>8} | {'Limit':>6} | {'Margin'}")
    for name, pt, pm, rth, tjlim in thermals:
        tj_t = T_A + pt * rth
        tj_m = T_A + pm * rth
        print(f"  {name:<32} | {pt*1e3:5.0f}mW | {rth:5.1f}  | {tj_t:6.1f} C | {tj_m:6.1f} C | {tjlim:5.0f}C | +{tjlim-tj_m:4.1f} C")


if __name__ == "__main__":
    res_I = analyze_current_channel()
    res_V = analyze_voltage_channel()
    analyze_power_calc(res_I, res_V)
    analyze_temperature_channels()
    analyze_interfaces()
    analyze_power_and_thermals()
    print("\n[ALL CALCULATIONS COMPLETED SUCCESSFULLY]")
