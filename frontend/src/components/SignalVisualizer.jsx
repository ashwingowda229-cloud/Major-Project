import React from 'react';

export default function SignalVisualizer({
  splits = [26, 26, 26, 26],
  baselineSplits = [26, 26, 26, 26],
  cycleLength = 120,
}) {
  const phases = [
    { name: 'Phase 1: N-S Through', color: '#10b981' },
    { name: 'Phase 2: N-S Left Turns', color: '#3b82f6' },
    { name: 'Phase 3: E-W Through', color: '#8b5cf6' },
    { name: 'Phase 4: E-W Left Turns', color: '#f59e0b' },
  ];

  return (
    <div style={{ marginTop: '16px' }}>
      <div style={{ marginBottom: '14px' }}>
        <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginBottom: '6px' }}>
          GA-Optimized Green Split Distribution (Cycle: {cycleLength}s, Clearance: 16s)
        </div>
        <div
          style={{
            display: 'flex',
            height: '32px',
            borderRadius: '6px',
            overflow: 'hidden',
            border: '1px solid #cbd5e1',
          }}
        >
          {splits.map((sec, idx) => {
            const widthPct = (sec / (cycleLength - 16)) * 100;
            return (
              <div
                key={idx}
                style={{
                  width: `${widthPct}%`,
                  backgroundColor: phases[idx].color,
                  color: '#ffffff',
                  fontSize: '12px',
                  fontWeight: 700,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  transition: 'width 0.3s ease',
                }}
                title={`${phases[idx].name}: ${sec} seconds (${widthPct.toFixed(1)}%)`}
              >
                {sec}s
              </div>
            );
          })}
        </div>
      </div>

      {/* Baseline Comparison Bar */}
      <div style={{ marginBottom: '16px' }}>
        <div style={{ fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
          Baseline Pre-timed Fixed Splits Comparison:
        </div>
        <div
          style={{
            display: 'flex',
            height: '20px',
            borderRadius: '4px',
            overflow: 'hidden',
            opacity: 0.75,
            border: '1px solid #e2e8f0',
          }}
        >
          {baselineSplits.map((sec, idx) => {
            const widthPct = (sec / (cycleLength - 16)) * 100;
            return (
              <div
                key={idx}
                style={{
                  width: `${widthPct}%`,
                  backgroundColor: phases[idx].color,
                  color: '#ffffff',
                  fontSize: '11px',
                  fontWeight: 600,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                {sec}s
              </div>
            );
          })}
        </div>
      </div>

      {/* Phase Legends */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px' }}>
        {phases.map((p, idx) => (
          <div
            key={idx}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '6px 10px',
              backgroundColor: 'rgba(15, 23, 42, 0.7)',
              border: '1px solid rgba(148, 163, 184, 0.14)',
              borderRadius: '6px',
              fontSize: '12px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span
                style={{
                  width: '10px',
                  height: '10px',
                  borderRadius: '2px',
                  backgroundColor: p.color,
                }}
              />
              <span style={{ color: '#cbd5e1', fontWeight: 500 }}>{p.name}</span>
            </div>
            <span style={{ fontWeight: 700, color: '#ffffff' }}>{splits[idx]}s</span>
          </div>
        ))}
      </div>
    </div>
  );
}
