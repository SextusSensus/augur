'use client';

import * as React from 'react';
import { Camera, CircleDot, Clapperboard, MoveRight, Play, Route, Sparkles, TrendingUp } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';

export type CameraPathPreset = 'orbit' | 'dolly' | 'crane' | 'drone';
export type CameraPathRun = { id: number; preset: CameraPathPreset; duration: number; focalLength: number };

const presets: { id: CameraPathPreset; label: string; icon: typeof CircleDot; description: string }[] = [
  { id: 'orbit', label: 'Orbit', icon: CircleDot, description: 'Circle the subject' },
  { id: 'dolly', label: 'Dolly in', icon: MoveRight, description: 'Push toward focus' },
  { id: 'crane', label: 'Crane', icon: TrendingUp, description: 'Rise and reveal' },
  { id: 'drone', label: 'Drone', icon: Route, description: 'Wide aerial arc' },
];

export function CameraDirector({ onPreview, onGenerate, ready }: { onPreview: (run: CameraPathRun) => void; onGenerate: (run: CameraPathRun) => void; ready: boolean }) {
  const [preset, setPreset] = React.useState<CameraPathPreset>('orbit');
  const [duration, setDuration] = React.useState(8);
  const [focalLength, setFocalLength] = React.useState(35);

  return <div className="absolute bottom-5 right-5 z-20 w-[min(560px,calc(100%-2.5rem))] rounded-2xl border border-white/10 bg-[#07100f]/90 p-4 text-white shadow-2xl backdrop-blur-xl">
    <div className="flex items-start justify-between gap-4"><div><p className="flex items-center gap-2 text-sm font-medium"><Clapperboard className="size-4 text-primary" /> Camera director</p><p className="mt-1 text-xs text-white/45">Preview an exact 6-DoF path before generative rendering.</p></div><span className="rounded-full border border-primary/20 bg-primary/10 px-2 py-1 text-[10px] uppercase tracking-[.14em] text-primary">Spatial path</span></div>
    <div className="mt-4 grid grid-cols-4 gap-2">{presets.map(item => { const Icon = item.icon; const active = preset === item.id; return <button key={item.id} type="button" onClick={() => setPreset(item.id)} className={`rounded-xl border p-2.5 text-left transition ${active ? 'border-primary/60 bg-primary/15 text-white' : 'border-white/10 bg-white/[.03] text-white/55 hover:bg-white/[.07]'}`}><Icon className="size-4" /><span className="mt-2 block text-xs font-medium">{item.label}</span><span className="mt-0.5 hidden text-[10px] text-white/35 sm:block">{item.description}</span></button> })}</div>
    <div className="mt-4 grid gap-4 sm:grid-cols-2"><label className="space-y-2"><span className="flex justify-between text-[11px] text-white/55"><span>Duration</span><span className="font-mono text-white">{duration}s</span></span><Slider value={duration} min={3} max={30} step={1} onValueChange={value => setDuration(Number(value))} /></label><label className="space-y-2"><span className="flex justify-between text-[11px] text-white/55"><span>Lens</span><span className="font-mono text-white">{focalLength}mm</span></span><Slider value={focalLength} min={18} max={85} step={1} onValueChange={value => setFocalLength(Number(value))} /></label></div>
    <div className="mt-4 flex items-center gap-3"><div className="relative h-8 flex-1 overflow-hidden rounded-lg border border-white/10 bg-black/30"><svg viewBox="0 0 360 32" className="h-full w-full" aria-label={`${preset} camera trajectory`}><path d={preset === 'orbit' ? 'M12 21 C80 0 140 30 205 13 S300 3 348 17' : preset === 'dolly' ? 'M12 23 L348 9' : preset === 'crane' ? 'M12 25 C130 27 205 17 348 5' : 'M12 24 C72 2 132 30 194 12 S292 2 348 8'} fill="none" stroke="rgba(94,234,212,.28)" strokeWidth="8" strokeLinecap="round"/><path d={preset === 'orbit' ? 'M12 21 C80 0 140 30 205 13 S300 3 348 17' : preset === 'dolly' ? 'M12 23 L348 9' : preset === 'crane' ? 'M12 25 C130 27 205 17 348 5' : 'M12 24 C72 2 132 30 194 12 S292 2 348 8'} fill="none" stroke="rgb(94,234,212)" strokeWidth="1.5" strokeDasharray="4 5"/><circle cx="12" cy={preset === 'crane' ? 25 : preset === 'dolly' ? 23 : preset === 'drone' ? 24 : 21} r="3" fill="rgb(94,234,212)"/><circle cx="348" cy={preset === 'orbit' ? 17 : preset === 'dolly' ? 9 : preset === 'crane' ? 5 : 8} r="3" fill="white"/></svg></div><Button size="sm" variant="outline" disabled={!ready} onClick={() => onPreview({ id: Date.now(), preset, duration, focalLength })}><Play className="size-3.5" /> {ready ? 'Preview' : 'Loading…'}</Button><Button size="sm" disabled={!ready} onClick={() => onGenerate({ id: Date.now(), preset, duration, focalLength })}><Sparkles className="size-3.5" /> Generate world</Button></div>
    <div className="mt-3 flex items-center gap-2 text-[10px] text-white/35"><Camera className="size-3" /><span>Preview is free geometry. Generate world creates unseen views, rebuilds the splat, and renders the directed cinematic.</span></div>
  </div>;
}
