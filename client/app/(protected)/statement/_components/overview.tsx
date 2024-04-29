'use client'

import React, { useEffect, useState } from 'react'
import { Expense, Fee, Income } from '../validations'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import YearSelector from './year-selector'
import { LabelChart } from './label-chart'

type OverviewProps = {
    incomes: Income[]
    expenses: Expense[]
}

interface ChartData extends Record<string, number> {
    timestamp: number
}

const prepareData = (incomes: Income[], expenses: Expense[]): {
    years: string[]
    charData: ChartData[]
    incomeStacks: Array<string>
    expenseStacks: Array<string>
} => {
    // extract unique years from incomes and expenses
    const years = Array.from(new Set([...incomes.map(i => String(i.txn_year)), ...expenses.map(e => String(e.txn_year))]));

    const dates = Array.from(new Set([...incomes.map(({ txn_year, txn_month }) => `${txn_year}-${txn_month}`), ...expenses.map(({ txn_year, txn_month }) => `${txn_year}-${txn_month}`)]));

    const data = dates.map(date => {
        const chartData: ChartData = { timestamp: new Date(date).getTime() }

        const year = date.split('-')[0]
        const month = date.split('-')[1]

        const filteredIncomes = incomes.filter(i => i.txn_year === Number(year) && i.txn_month === Number(month))
        const filteredExpenses = expenses.filter(i => i.txn_year === Number(year) && i.txn_month === Number(month))

        filteredIncomes.forEach(({ txn_label, txn_amount }) => {
            chartData[txn_label] = txn_amount
        })

        filteredExpenses.forEach(({ txn_label, txn_amount }) => {
            chartData[txn_label] = txn_amount
        })


        return chartData
    })

    

    const incomeStacks = Array.from(new Set(incomes.map(({ txn_label }) => txn_label)))
    const expenseStacks = Array.from(new Set(expenses.map(({ txn_label }) => txn_label)))

    return {
        years: [...years],
        charData: data.sort((a, b) => a.timestamp - b.timestamp),
        incomeStacks,
        expenseStacks,
    }
}

export default function Overview({ incomes, expenses }: OverviewProps) {

    const { years, charData: initialChartData, incomeStacks, expenseStacks } = prepareData(incomes, expenses)

    const [selectedYear, setSelectedYear] = useState(years[years.length - 1])
    const [data, setData] = useState<ChartData[]>(initialChartData)

    useEffect(() => {
        const filteredChartData = initialChartData.filter(({ timestamp }) => (new Date(timestamp)).toISOString().startsWith(selectedYear))
        setData([...filteredChartData])
    }, [selectedYear])

    return (
        <Card className='w-full'>
            <CardHeader>
                <CardTitle>График</CardTitle>
                <CardDescription>Сарын дундаж орлого зарлагын график</CardDescription>
            </CardHeader>
            <CardContent>
                <div className='flex justify-end mb-4'>
                    <YearSelector value={selectedYear} years={years} onChange={setSelectedYear} />
                </div>
                <LabelChart data={data} incomeStacks={incomeStacks} expenseStacks={expenseStacks}/>
            </CardContent>
        </Card>
    )
}
