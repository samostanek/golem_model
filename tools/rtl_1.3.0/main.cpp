// Drives pidchain cycle by cycle. Input file (text): line 1 "kp ki kd n_steps steps_per_sample";
// line 2 "n_sp t_ms v ... "; line 3 "n_ff t_ms v ..."; then n_steps Ip values [counts], one per
// 25 us step (3125 cycles, held). The trigger rises at t = 0. Output: DAC A as a signed code
// (the RTL writes ~sum), sampled at the END of every steps_per_sample-th step.
#include "Vpidchain.h"
#include "verilated.h"
#include <cstdio>
#include <vector>
#include <cmath>
struct Pwl { std::vector<double> t, v; };
static Pwl readpwl(FILE* f) { int n; Pwl p; fscanf(f, "%d", &n); p.t.resize(n); p.v.resize(n);
  for (int i = 0; i < n; i++) fscanf(f, "%lf %lf", &p.t[i], &p.v[i]); return p; }
static int pwl_at(const Pwl& p, long cyc) {   // the RTL's PWL: per-cycle slope accumulator, floor
  double tms = cyc / 125000.0;
  if (p.t.empty()) return 0;
  if (tms <= p.t[0]) return (int)std::floor(p.v[0]);
  for (size_t i = 1; i < p.t.size(); i++) if (tms <= p.t[i]) {
    double v = p.v[i-1] + (p.v[i] - p.v[i-1]) * (tms - p.t[i-1]) / (p.t[i] - p.t[i-1]); return (int)std::floor(v); }
  return (int)std::floor(p.v.back());
}
int main(int argc, char** argv) {
  FILE* f = fopen(argv[1], "r"); FILE* o = fopen(argv[2], "w");
  int kp, ki, kd, nsteps, sps; fscanf(f, "%d %d %d %d %d", &kp, &ki, &kd, &nsteps, &sps);
  Pwl sp = readpwl(f), ff = readpwl(f);
  std::vector<int> ip(nsteps); for (int i = 0; i < nsteps; i++) fscanf(f, "%d", &ip[i]);
  Vpidchain* m = new Vpidchain;
  m->kp_i = kp & 0x3FFF; m->ki_i = ki & 0x3FFF; m->kd_i = kd & 0x3FFF;
  m->rstn_i = 0; m->trig_i = 0; m->ip_i = 0; m->sp_i = 0; m->ff_i = 0;
  for (int i = 0; i < 8; i++) { m->clk_i = 0; m->eval(); m->clk_i = 1; m->eval(); }
  m->rstn_i = 1;
  for (int i = 0; i < 8; i++) { m->clk_i = 0; m->eval(); m->clk_i = 1; m->eval(); }
  const long CPS = 3125;   // cycles per 25 us step
  // the trigger synchronizer takes 2 cycles; the window counter starts at the pulse: align cycle 0 to it
  m->trig_i = 1;
  for (int i = 0; i < 2; i++) { m->clk_i = 0; m->eval(); m->clk_i = 1; m->eval(); }
  for (long s = 0; s < nsteps; s++) {
    for (long c = 0; c < CPS; c++) {
      long cyc = s * CPS + c;
      m->ip_i = ip[s] & 0x3FFF;
      m->sp_i = pwl_at(sp, cyc) & 0x3FFF;
      m->ff_i = pwl_at(ff, cyc) & 0x3FFF;
      m->clk_i = 0; m->eval(); m->clk_i = 1; m->eval();
    }
    if ((s + 1) % sps == 0) {
      int code = (~m->dac_a_o) & 0x3FFF; if (code & 0x2000) code -= 0x4000;
      fprintf(o, "%d\n", m->window_o ? code : 0);
    }
  }
  fclose(o); delete m; return 0;
}
