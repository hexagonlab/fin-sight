"use client"

import { format } from "date-fns";
import { mn } from "date-fns/locale";
import { Bar, BarChart, ResponsiveContainer, XAxis, YAxis, CartesianGrid, Tooltip, Rectangle, Legend } from "recharts"



type BarChartProps<T> = {
    data: T[],
    incomeStacks: Array<string>,
    expenseStacks: Array<string>,
}

// Override console.error
// This is a hack to suppress the warning about missing defaultProps in recharts library as of version 2.12
// @link https://github.com/recharts/recharts/issues/3615
const error = console.error;
console.error = (...args: any) => {
    if (/defaultProps/.test(args[0])) return;
    error(...args);
};

const INCOME_COLORS = [
    '#58D68D',
    '#27AE60',
    '#16A085',
    '#2ECC71',
    '#1ABC9C',
    '#3498DB',
    '#2980B9',
    '#34495E',
    '#2C3E50',
    '#95A5A6',
]

const EXPENSE_COLORS = [
    '#E74C3C',
    '#E67E22',
    '#F39C12',
    '#D35400',
    '#8E44AD',
    '#9B59B6',
    '#BDC3C7',
    '#ECF0F1',
    '#E74C3C',
]

export function LabelChart<T>({ data, incomeStacks, expenseStacks }: BarChartProps<T>) {
    return (
        <ResponsiveContainer width="100%" height={350}>
            <BarChart data={data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                    dataKey="timestamp"
                    stroke="#888888"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(value: number) => `${format(new Date(value), 'LLL', { locale: mn })}`}
                />
                <YAxis
                    stroke="#888888"
                    type="number"
                    fontSize={8}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(value: number) => `${value.toLocaleString()}₮`}
                />
                <Tooltip
                    formatter={(value, name, props) => {
                        const formattedValue = value.toLocaleString() + '₮'
                        // const formattedName = name === 'income' ? 'Бусад орлого' : name === 'expense' ? 'Бусад зарлага' : 'Шимтгэл'
                        return [formattedValue, name]
                    }}
                    labelFormatter={(value) => `${format(new Date(value), 'LLL', { locale: mn })}`}
                />
                <Legend formatter={(v) => {
                    // return v === 'income' ? 'Бусад орлого' : v === 'expense' ? 'Бусад зарлага' : 'Шимтгэл'
                    return v
                }} />
                {incomeStacks.map((stack, idx) => (
                    <Bar
                    key={`income-stack-${idx}`}
                    stackId="a"
                    dataKey={stack}
                    fill={INCOME_COLORS[idx]}
                />
                ))}
                {expenseStacks.map((stack, idx) => (
                    <Bar
                    key={`expense-stack-${idx}`}
                    stackId="b"
                    dataKey={stack}
                    fill={EXPENSE_COLORS[idx]}
                />
                ))}
            </BarChart>
        </ResponsiveContainer>
    )
}
