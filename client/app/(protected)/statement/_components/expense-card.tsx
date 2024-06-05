import {
    Card,
    CardContent,
    CardHeader,
    CardTitle,
} from "@/components/ui/card"
import { Expense, IncomeFrequency } from "../validations"
import { calculateAvgTxnAmount, tugrikFormatter } from "@/lib/utils"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { groupBy, orderBy, sum } from "lodash"
import { FrequencyCard } from "./frequency-card"

type ExpenseCardProps = {
    data: Expense[]
    frequencyData: IncomeFrequency[]
}

export default function ExpenseCard({ data, frequencyData }: ExpenseCardProps) {

    const groupedByTxnLabel = groupBy(data, ({ txn_label }) => txn_label)
    const avgTxnAmountsOfTxnLabels = Object.entries(groupedByTxnLabel).map(([k, v]) => {
        return {
            label: k,
            avgTxnAmount: calculateAvgTxnAmount(v!)
        }
    })
    const totalAvgExpense = avgTxnAmountsOfTxnLabels.reduce((acc, { avgTxnAmount }) => acc + avgTxnAmount, 0)
    const totalExpense = sum(data.map(i => i.txn_amount));

    return (
        <Card className="rounded-3xl">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium ">
                    Нийт зарлага
                </CardTitle>
            </CardHeader>
            <CardContent >
                <div className="text-2xl font-bold">{tugrikFormatter(totalExpense)}</div>
            </CardContent>
            <Separator />
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium ">
                    Сарын дундаж зарлага
                </CardTitle>
            </CardHeader>
            <CardContent >
                <div className="text-2xl font-bold">{tugrikFormatter(totalAvgExpense)}</div>
                <Separator className="my-4" />
                <div className="flex flex-col gap-4 text-xs">
                    {orderBy(avgTxnAmountsOfTxnLabels, ['avgTxnAmount'], ['desc']).map(({ label, avgTxnAmount }, idx) =>
                        <div key={`eg-${idx}`} className="flex justify-between items-center">
                            <Badge variant={'outline'} >{label}</Badge>
                            <div className="font-medium">{tugrikFormatter(avgTxnAmount)}</div>
                        </div>
                    )}
                </div>
                <Separator className="my-4" />
                <FrequencyCard title="Давтамжит зарлага" data={frequencyData} />
            </CardContent>
        </Card>
    )
}
