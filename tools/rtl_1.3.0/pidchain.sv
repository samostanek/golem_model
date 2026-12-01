// Harness for the 1.3.0 current_stab_core path from the reconstructed Ip to DAC A,
// with the RTL modules unchanged. Bypassed: the Rogowski integrator (Ip is fed in counts)
// and the bus registers (gains and the PWL outputs are ports, driven from C++).
module pidchain #(parameter int unsigned WINDOW_CYCLES = 125_000_000 / 1000 * 130) (
  input  logic               clk_i,
  input  logic               rstn_i,
  input  logic               trig_i,
  input  logic signed [13:0] ip_i,        // reconstructed plasma current [counts]
  input  logic signed [13:0] sp_i,        // PWL channel 0: current setpoint
  input  logic signed [13:0] ff_i,        // PWL channel 1: feed-forward
  input  logic signed [13:0] kp_i,
  input  logic signed [13:0] ki_i,
  input  logic signed [13:0] kd_i,
  output logic        [13:0] dac_a_o,
  output logic               window_o
);
  localparam int unsigned CNT_W = $clog2(WINDOW_CYCLES);
  logic trig_pulse, window_active, int_rst;
  logic [CNT_W-1:0] window_cnt;
  shot_window #(.WINDOW_CYCLES(WINDOW_CYCLES)) i_win (
    .clk_i(clk_i), .rstn_i(rstn_i), .trig_i(trig_i), .trig_pulse_o(trig_pulse),
    .window_active_o(window_active), .window_cnt_o(window_cnt), .int_rst_o(int_rst));
  logic signed [13:0] pid_in_a, pid_in_b, pid_out_a, pid_out_b, control_a;
  always_ff @(posedge clk_i) begin
    if (!rstn_i) begin pid_in_a <= '0; pid_in_b <= '0; end
    else begin pid_in_a <= ip_i - sp_i; pid_in_b <= ip_i; end
  end
  logic signed [13:0] z [2][2];
  logic signed [13:0] kp [2][2];
  logic signed [13:0] ki [2][2];
  logic signed [13:0] kd [2][2];
  logic               ir [2][2];
  always_comb begin
    for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++) begin
      z[a][b] = '0; kp[a][b] = '0; ki[a][b] = '0; kd[a][b] = '0; ir[a][b] = 1'b0;
    end
    kp[0][0] = kp_i; ki[0][0] = ki_i; kd[0][0] = kd_i;
  end
  pid_controller i_pid (.clk_i(clk_i), .rstn_i(rstn_i), .int_rst_i(int_rst), .in_a_i(pid_in_a), .in_b_i(pid_in_b),
    .out_a_o(pid_out_a), .out_b_o(pid_out_b), .setpoint_i(z), .kp_i(kp), .ki_i(ki), .kd_i(kd), .int_reset_i(ir));
  output_integrator #(.W(14), .SHIFT(17)) i_out (.clk_i(clk_i), .rstn_i(rstn_i), .int_rst_i(int_rst),
    .pid_i(pid_out_a), .out_o(control_a));
  logic signed [14:0] sa, sb;
  logic [13:0] dac_b;
  dac_output #(.W(14)) i_dac (.window_active_i(window_active), .pid_a_i(control_a), .pid_b_i(pid_out_b),
    .feedforward_i(ff_i), .dac_a_sum_o(sa), .dac_b_sum_o(sb), .dac_a_o(dac_a_o), .dac_b_o(dac_b));
  assign window_o = window_active;
endmodule
