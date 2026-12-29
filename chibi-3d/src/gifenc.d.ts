declare module 'gifenc' {
  export function GIFEncoder(o?: object): { writeFrame(ix: Uint8Array, w: number, h: number, o?: { palette?: number[][]; delay?: number; repeat?: number; transparent?: boolean; transparentIndex?: number; dispose?: number }): void; finish(): void; bytes(): Uint8Array }
  export function quantize(d: Uint8Array | Uint8ClampedArray, n: number, o?: object): number[][]
  export function applyPalette(d: Uint8Array | Uint8ClampedArray, p: number[][], f?: string): Uint8Array
}
