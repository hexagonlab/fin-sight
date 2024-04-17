"use client"

import { Bar, BarChart, ResponsiveContainer, XAxis, YAxis, CartesianGrid, Tooltip, Rectangle, Legend } from "recharts"

type BarChartProps<T> = {
    data: T[]
}

// Override console.error
// This is a hack to suppress the warning about missing defaultProps in recharts library as of version 2.12
// @link https://github.com/recharts/recharts/issues/3615
const error = console.error;
console.error = (...args: any) => {
    if (/defaultProps/.test(args[0])) return;
    error(...args);
};

export function LabelChart<T>({ data }: BarChartProps<T>) {
    return (
        <ResponsiveContainer width="100%" height={350}>
            <BarChart data={data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                    dataKey="date"
                    stroke="#888888"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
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
                        const formattedName = name === 'income' ? 'Бусад орлого' : name === 'expense' ? 'Бусад зарлага' : 'Шимтгэл'
                        return [formattedValue, formattedName]
                    }}
                />
                <Legend formatter={(v) => {
                    return v === 'income' ? 'Бусад орлого' : v === 'expense' ? 'Бусад зарлага' : 'Шимтгэл'
                }} />
                <Bar
                    dataKey="income"
                    fill="#10b981"
                    radius={[4, 4, 0, 0]}
                    className=" fill-emerald-500"
                />
                <Bar
                    dataKey="expense"
                    fill="#f43f5e"
                    radius={[4, 4, 0, 0]}
                    className=" fill-rose-500"
                />
                <Bar
                    dataKey="fee"
                    fill="#6366f1"
                    radius={[4, 4, 0, 0]}
                    className=" fill-indigo-500"
                />
            </BarChart>
        </ResponsiveContainer>
    )
}
