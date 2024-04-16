'use client'

import React, { useEffect, useState } from 'react'
import { Expense, Income } from '../validations'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import YearSelector from './year-selector'
import { Chart } from './chart'

type OverviewProps = {
    incomes: Income[]
    expenses: Expense[]
}

type ChartData = {
    date: string
    income: number
    expense: number
}

const prepareData = (incomes: Income[], expenses: Expense[]): {
    years: string[],
    charData: ChartData[]
} => {
    // extract unique years from incomes and expenses
    const years = Array.from(new Set([...incomes.map(i => String(i.txn_year)), ...expenses.map(e => String(e.txn_year))]));

    const dates = Array.from(new Set([...incomes.map(({ txn_year, txn_month }) => `${txn_year}-${txn_month}`), ...expenses.map(({ txn_year, txn_month }) => `${txn_year}-${txn_month}`)]));

    const data = dates.map(date => {
        const year = date.split('-')[0]
        const month = date.split('-')[1]

        const income = incomes.find(i => i.txn_year === Number(year) && i.txn_month === Number(month))?.txn_amount || 0
        const expense = expenses.find(e => e.txn_year === Number(year) && e.txn_month === Number(month))?.txn_amount || 0

        return {
            date,
            income,
            expense,
        }
    })

    return {
        years: [...years],
        charData: data
    }
}

export default function Overview({ incomes, expenses }: OverviewProps) {

    const { years, charData: initialChartData } = prepareData(incomes, expenses)

    const [selectedYear, setSelectedYear] = useState(years[years.length - 1])
    const [data, setData] = useState<ChartData[]>(initialChartData)

    useEffect(() => {
        const filteredChartData = initialChartData.filter(({ date }) => date.startsWith(selectedYear))
        setData([...filteredChartData])
    }, [selectedYear])


    return (
        <Card className='w-full'>
            <CardHeader>
                <CardTitle>Overview</CardTitle>
                <CardDescription>detailed overview by bar chart</CardDescription>
            </CardHeader>
            <CardContent>
                <div className='flex justify-end mb-4'>
                    <YearSelector value={selectedYear} years={years} onChange={setSelectedYear} />
                </div>
                <Chart data={data} />
            </CardContent>
        </Card>
    )
}
