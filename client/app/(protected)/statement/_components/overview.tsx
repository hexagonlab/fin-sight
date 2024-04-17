'use client'

import React, { useEffect, useState } from 'react'
import { Expense, Fee, Income } from '../validations'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import YearSelector from './year-selector'
import { LabelChart } from './label-chart'

type OverviewProps = {
    incomes: Income[]
    expenses: Expense[]
    fees: Fee[]
}

type ChartData = {
    date: string
    income: number
    expense: number
    fee: number
}

const prepareData = (incomes: Income[], expenses: Expense[], fees: Fee[]): {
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
        const fee = fees.find(e => e.txn_year === Number(year) && e.txn_month === Number(month))?.txn_amount || 0

        return {
            date,
            income,
            expense,
            fee
        }
    })

    return {
        years: [...years],
        charData: data
    }
}

export default function Overview({ incomes, expenses, fees }: OverviewProps) {

    const { years, charData: initialChartData } = prepareData(incomes, expenses, fees)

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
                <LabelChart data={data} />
            </CardContent>
        </Card>
    )
}
