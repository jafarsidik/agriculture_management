/**
 * jsdom tidak menyediakan `ResizeObserver`, padahal beberapa komponen
 * frappe-ui (berbasis reka-ui, mis. Slider) membutuhkannya saat dipasang.
 * Stub kosong cukup: ukuran elemen tidak dipakai di unit test.
 */
if (typeof globalThis.ResizeObserver === 'undefined') {
  class ResizeObserverStub {
    observe(): void {}
    unobserve(): void {}
    disconnect(): void {}
  }
  globalThis.ResizeObserver = ResizeObserverStub as unknown as typeof ResizeObserver
}