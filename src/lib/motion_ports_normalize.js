// motion_ports_normalize.js — category fix-up for motion_ports.js.
//
// Vivify's four looping emphasis moves are declared in the VIVIFY source table so their
// keyframes stay beside the other Vivify ports. motion_ports.js initially registers that whole
// table as entrances, then also registers those four as emphasis. Remove the duplicate entrance
// registrations here so each port has exactly one semantic category and the public counts match
// the documented 109 entrances + 18 emphasis + 11 exits = 138 ports.
(function () {
  'use strict';
  if (!window.MOTION) return;
  const M = window.MOTION;
  ['vvPulsate', 'vvFlash', 'vvShakeX', 'vvShakeY'].forEach(function (name) {
    if (M.entries) delete M.entries[name];
  });
  const ported = function (bank) {
    return Object.keys(bank || {}).filter(function (name) { return M.portOf && M.portOf(name); }).length;
  };
  M.portCounts = {
    entrances: ported(M.entries),
    emphasis: ported(M.emphasis),
    exits: ported(M.exits)
  };
  M.portCounts.total = M.portCounts.entrances + M.portCounts.emphasis + M.portCounts.exits;
  if (M.portCounts.entrances !== 109 || M.portCounts.emphasis !== 18 || M.portCounts.exits !== 11) {
    console.warn('Unexpected motion port counts', M.portCounts);
  }
})();
