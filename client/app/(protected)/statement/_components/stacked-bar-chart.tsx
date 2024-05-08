'use client'

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  LogarithmicScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  TooltipItem,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';
import { COLORS } from '@/utils/data/chart';
import { mean } from 'lodash';
import { format } from 'date-fns';
import { mn } from 'date-fns/locale';
import { TXN_LABELS } from '@/utils/data/labels';

ChartJS.register(
  CategoryScale,
  LinearScale,
  LogarithmicScale,
  BarElement,
  Title,
  Tooltip,
  Legend
);

export const options = {
  plugins: {
    tooltip: {
      callbacks: {
        label: function(context: TooltipItem<'bar'>) {
          let label = context.dataset.label || '';

          if (label) {
              label += ': ';
          }
          if (context.parsed.y !== null) {
              label += `${context.parsed.y.toLocaleString()} ₮`;
          }
          return label;
      }
      }
    }
  },
  responsive: true,
  scales: {
    x: {
      stacked: true,
    },
    y: {
      stacked: true,
      type: 'logarithmic' as const,
    },
  },
};

export interface IDataSet {
    label: string;
    data: number[];
    stack: string;
}

interface StackedBarChartProps {
  chartData: {
    labels: string[];
    datasets: IDataSet[];
  }
}

export default function StackedBarChart({ chartData: { labels, datasets } }: StackedBarChartProps) {
  const charData = {
      labels: labels.map(l => format(new Date(l), 'LLL', { locale: mn})),
      datasets: datasets.map((d, idx) => {
          return {
              ...d,
              label: TXN_LABELS[d.label as keyof typeof TXN_LABELS],
              backgroundColor: COLORS[idx]
          }
      }).sort((a, b) => mean(a.data) - mean(b.data))
  }
  return <Bar options={options} data={charData} />;
}
