"use client";

import { useMemo, useState } from "react";

export type TwinMeasurement = {
  vital_type: string;
  value: number;
  unit: string;
  measured_at: string;
  recorded_at: string;
  source?: string;
  is_abnormal: boolean;
};

const dateFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium", timeStyle: "short", timeZone: "UTC",
});
const changeFormat = new Intl.NumberFormat(undefined, {
  maximumSignificantDigits: 8, signDisplay: "exceptZero",
});
const measurementLabels: Record<string, string> = {
  egfr: "eGFR",
  hba1c: "HbA1c",
  inr: "INR",
  blood_pressure_systolic: "Systolic blood pressure",
  blood_pressure_diastolic: "Diastolic blood pressure",
};

function measurementLabel(type: string) {
  return measurementLabels[type] ?? (type.charAt(0).toUpperCase() + type.slice(1).replaceAll("_", " "));
}

export default function MeasurementHistory({ measurements }: { measurements: TwinMeasurement[] }) {
  const [selected, setSelected] = useState("");
  const byType = useMemo(() => {
    const groups = new Map<string, TwinMeasurement[]>();
    for (const measurement of [...measurements].sort((a, b) =>
      Date.parse(b.measured_at) - Date.parse(a.measured_at) || Date.parse(b.recorded_at) - Date.parse(a.recorded_at)
    )) {
      const group = groups.get(measurement.vital_type) ?? [];
      group.push(measurement);
      groups.set(measurement.vital_type, group);
    }
    return groups;
  }, [measurements]);
  const types = [...byType.keys()].sort((a, b) => measurementLabel(a).localeCompare(measurementLabel(b)));
  const active = byType.has(selected) ? selected : types[0];
  const readings = byType.get(active) ?? [];
  const latest = readings[0];
  const previous = latest && readings.find((reading) => Date.parse(reading.measured_at) < Date.parse(latest.measured_at));
  const change = previous && latest.unit && latest.unit === previous.unit
    ? changeFormat.format(latest.value - previous.value)
    : null;

  return (
    <section aria-labelledby="measurement-history" className="rounded-2xl border border-slate-700 bg-slate-900 p-6">
      <h3 id="measurement-history" className="text-xl font-semibold">Measurement history</h3>
      {!latest ? (
        <p className="mt-4 text-sm text-slate-400">No measurements recorded.</p>
      ) : (
        <>
          <label className="mt-4 block text-sm text-slate-300">
            Measurement
            <select value={active} onChange={(event) => setSelected(event.target.value)}
              className="mt-1 block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white">
              {types.map((type) => <option key={type} value={type}>{measurementLabel(type)}</option>)}
            </select>
          </label>
          {change !== null && (
            <p className="mt-3 text-sm text-cyan-200">Change from previous reading {change} {latest.unit}</p>
          )}
          <div className="mt-3 max-h-72 overflow-auto">
            <table aria-label={`${measurementLabel(active)} readings`} className="w-full text-left text-sm">
              <thead className="sticky top-0 bg-slate-900 text-xs text-slate-300">
                <tr>
                  <th scope="col" className="py-2 pr-2">Measured (UTC)</th>
                  <th scope="col" className="py-2 pr-2">Recorded (UTC)</th>
                  <th scope="col" className="py-2 pr-2">Reading</th>
                  <th scope="col" className="py-2">Source</th>
                </tr>
              </thead>
              <tbody>
                {readings.map((reading, index) => (
                  <tr key={`${reading.measured_at}-${index}`} className="border-t border-slate-800">
                    <td className="py-2 pr-2 text-slate-300">
                      <time dateTime={reading.measured_at}>{dateFormat.format(new Date(reading.measured_at))}</time>
                    </td>
                    <td className="py-2 pr-2 text-slate-300">
                      <time dateTime={reading.recorded_at}>{dateFormat.format(new Date(reading.recorded_at))}</time>
                    </td>
                    <td className="py-2 pr-2 font-semibold text-white">
                      {reading.value} {reading.unit}
                      {index === 0 && <span className="block text-xs font-normal text-cyan-200">Latest recorded reading</span>}
                      {index > 0 && Date.parse(readings[index - 1].measured_at) === Date.parse(reading.measured_at)
                        && <span className="block text-xs font-normal text-slate-400">Another entry at the same measured time</span>}
                      {reading.is_abnormal && <span className="block text-xs font-normal text-amber-300">Flagged in record</span>}
                    </td>
                    <td className="py-2 text-slate-300">{reading.source || "Unknown"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
