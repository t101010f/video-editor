import React from 'react';
import {AbsoluteFill, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

const font = new FontFace('Tajawal', `url(${staticFile('Tajawal-ExtraBold.ttf')})`);
font.load().then(() => document.fonts.add(font));

type Props = {title: string; subtitle: string; accent: string};

// بطاقة عنوان: دخول بنابض + خط مضيء. تُستخدم كبداية للفيديو أو فاصل.
export const TitleCard: React.FC<Props> = ({title, subtitle, accent}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const s = spring({frame, fps, config: {damping: 14}});
  const out = interpolate(frame, [durationInFrames - 10, durationInFrames], [1, 0], {extrapolateLeft: 'clamp'});
  const line = interpolate(frame, [8, 30], [0, 420], {extrapolateRight: 'clamp', extrapolateLeft: 'clamp'});
  return (
    <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 45%, #10182b, #05070c 70%)', justifyContent: 'center', alignItems: 'center', fontFamily: 'Tajawal', direction: 'rtl', opacity: out}}>
      <div style={{transform: `scale(${0.85 + 0.15 * s}) translateY(${(1 - s) * 60}px)`, opacity: s, textAlign: 'center'}}>
        <div style={{fontSize: 120, color: 'white', lineHeight: 1.2}}>{title}</div>
        <div style={{height: 8, width: line, margin: '30px auto', borderRadius: 8, background: accent, boxShadow: `0 0 40px ${accent}`}} />
        <div style={{fontSize: 56, color: '#9fb4d9'}}>{subtitle}</div>
      </div>
    </AbsoluteFill>
  );
};
