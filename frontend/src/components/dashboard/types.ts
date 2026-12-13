import type { ChartValueFormatter, NumberCardProgress } from 'frappe-ui/charts'

/** Satu kartu ringkasan; presentasional, tanpa pengambilan data. */
export interface SummaryCard {
  key: string
  title: string
  value: number | string
  suffix?: string
  format?: ChartValueFormatter
  progress?: NumberCardProgress
}