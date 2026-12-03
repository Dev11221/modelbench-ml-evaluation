import { describe, expect, it } from 'vitest';
import { formatMetricLabel } from './metrics';
describe('formatMetricLabel', () => {
  it('turns metric keys into readable labels', () => {
    expect(formatMetricLabel('f1_macro')).toBe('f1 macro');
  });
});
