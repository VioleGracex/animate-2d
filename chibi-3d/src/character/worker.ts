import { buildStudio } from './build'
self.onmessage = (e: MessageEvent) => { try { (self as unknown as Worker).postMessage({ data: buildStudio(e.data.doc, e.data.draft) }) } catch (x) { (self as unknown as Worker).postMessage({ error: String((x as Error)?.message ?? x) }) } }
