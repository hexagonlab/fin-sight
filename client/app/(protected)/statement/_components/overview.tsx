'use client'

import React, { useEffect, useState } from 'react'
import { Expense, Income } from '../validations'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import YearSelector from './year-selector'
import StackedBarChart, { IDataSet } from './stacked-bar-chart'
import { sortBy } from 'lodash'

type OverviewProps = {
    incomes: Income[]
    expenses: Expense[]
}

const prepareData = (incomes: Income[], expenses: Expense[], selectedYear?: string): {
    years: string[]
    labels: string[]
    datasets: IDataSet[]
} => {
    let sortedData = sortBy([...incomes, ...expenses], ['txn_year', 'txn_month'])
    let incomeData = sortBy(incomes, ['txn_year', 'txn_month'])
    let expenseData = sortBy(expenses, ['txn_year', 'txn_month'])

    if (selectedYear) {
        sortedData = sortedData.filter(({ txn_year }) => selectedYear === `${txn_year}`)
        incomeData = incomeData.filter(({ txn_year }) => selectedYear === `${txn_year}`)
        expenseData = expenseData.filter(({ txn_year }) => selectedYear === `${txn_year}`)
    }
    
    const income_labels = Array.from(new Set([...incomes.map(({ txn_label }) => `${txn_label}`)]));
    const expense_labels = Array.from(new Set([...expenses.map(({ txn_label }) => `${txn_label}`)]));
    const years = Array.from(new Set([...sortedData.map(i => String(i.txn_year))]));
    const txn_dates = Array.from(new Set([...sortedData.map(({ txn_year, txn_month }) => `${txn_year}-${txn_month}`)]));

    

    const incomeDatasets: IDataSet[] = income_labels.map(label => {

        const filtered = incomeData.filter(({txn_label}) => txn_label === label).map(({txn_amount}) => txn_amount)
        
        const incomeDataSet: IDataSet = {
            label: label,
            stack: 'Income',
            data: filtered
        }

        return incomeDataSet
    })

    const expenseDatasets: IDataSet[] = expense_labels.map(label => {
        const filtered = expenseData.filter(({txn_label}) => txn_label === label).map(({txn_amount}) => txn_amount)
        const incomeDataSet: IDataSet = {
            label: label,
            stack: 'Expense',
            data: filtered
        }

        return incomeDataSet
    })

    return {
        years,
        labels: txn_dates,
        datasets: [...incomeDatasets, ...expenseDatasets]
    }
}

export default function Overview({ incomes, expenses }: OverviewProps) {

    const { years, labels, datasets } = prepareData(incomes, expenses)

    const [selectedYear, setSelectedYear] = useState(years[years.length - 1])

    const [charData, setChartData] = useState<{
        labels: string[],
        datasets: IDataSet[]
    }>({
        labels,
        datasets
    })

    useEffect(() => {
      
        const { labels, datasets } = prepareData(incomes, expenses, selectedYear)

        setChartData({
            labels,
            datasets
        })
      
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
                {/* <LabelChart data={data} incomeStacks={incomeStacks} expenseStacks={expenseStacks}/> */}
                <StackedBarChart chartData={charData}/>
            </CardContent>
        </Card>
    )
}
