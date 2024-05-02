import React from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  LogarithmicScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';
import { faker } from '@faker-js/faker';
import { COLORS } from '@/utils/data/chart-colors';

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
    title: {
      display: false,
      text: 'Chart.js Bar Chart - Stacked',
    },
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
        labels,
        datasets: datasets.map((d, idx) => {
            return {
                ...d,
                backgroundColor: COLORS[idx]
            }
        })
    }
  return <Bar options={options} data={charData} />;
}
