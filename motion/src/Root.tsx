import React from 'react';
import {Composition} from 'remotion';
import {TitleCard} from './TitleCard';

// كل قالب موشن يُسجَّل هنا. المقاس الافتراضي 1080x1920 (ريلز).
export const Root: React.FC = () => (
  <>
    <Composition
      id="TitleCard"
      component={TitleCard}
      durationInFrames={75}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{title: 'عنوان الفيديو', subtitle: 'سطر فرعي', accent: '#4C8DFF'}}
    />
  </>
);
