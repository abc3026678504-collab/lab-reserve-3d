/** Local ES module adapter for the MIT-licensed Sakuga VFX core. */
declare const effects: {
  readonly calm: boolean
  readonly P: { fill: string; shade: string; line: string; accent: string }
  burst(x: number, y: number, options: { r: number; spikes: number; life: number }): void
  shards(x: number, y: number, options: { n: number; speed: number; size: number; life: number }): void
}
export default effects
