export const pullHandleDimensions = {
  pullHandleDiameter: { initial: 12, min: 8, max: 30 },
  pullHandleHeight: { initial: 8, min: 4, max: 25 }
};

export const rectangleDimensions = {
  rectWidth: { initial: 75, min: 20, max: 180 },
  rectHeight: { initial: 50, min: 20, max: 180 }
};

export const stampBorderDimensions = {
  stampBorderWidth: { initial: 1.2, min: 0.4, max: 8 },
  stampBorderHeight: { initial: 3.2, min: 0.4, max: 8 }
};

export const generators = {
  'cortador-carimbo': {
    id: 'cortador-carimbo',
    title: 'Cortador + Carimbo',
    description: 'Crie duas peças que encaixam a partir de uma única arte.',
    parts: [{ id: 'cortador', name: 'Cortador' }, { id: 'carimbo', name: 'Carimbo' }],
    defaults: {
      form: 'flor', size: 75, reference: 'longest', wallHeight: 13,
      wall: 0.85, tip: 0.45, chamfer: 2.2, grip: 3.5, gripHeight: 3,
      clearance: 0.85, stampBase: 4.5, relief: 3.2, inset: 5,
      mirror: true, recessed: false, stampBorder: false, removeArtRim: false, stroke: 0, smoothing: 0.07,
      stampBorderWidth: stampBorderDimensions.stampBorderWidth.initial,
      stampBorderHeight: stampBorderDimensions.stampBorderHeight.initial,
      pullHandle: false,
      pullHandleDiameter: pullHandleDimensions.pullHandleDiameter.initial,
      pullHandleHeight: pullHandleDimensions.pullHandleHeight.initial,
      rectWidth: rectangleDimensions.rectWidth.initial,
      rectHeight: rectangleDimensions.rectHeight.initial,
      brandCutter: false, brandStamp: false
    }
  }
};

export const defaultGenerator = generators['cortador-carimbo'];
