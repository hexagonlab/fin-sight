import {
    Card,
    CardContent,
    CardHeader,
    CardTitle,
} from "@/components/ui/card"
import { Expense } from "../validations"
import { calculateAvgTxnAmount } from "@/lib/utils"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { groupBy, sum } from "lodash"
import { TXN_LABELS } from "@/utils/data/labels"

type ExpenseCardProps = {
    data: Expense[]
}

export default function ExpenseCard({ data }: ExpenseCardProps) {
    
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
        <Card >
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium ">
                    Нийт зарлага
                </CardTitle>
            </CardHeader>
            <CardContent >
                <div className="text-2xl font-bold">{totalExpense.toLocaleString()} ₮</div>
            </CardContent>
            <Separator /> 
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium ">
                    Сарын дундаж зарлага
                </CardTitle>
            </CardHeader>
            <CardContent >
                <div className="text-2xl font-bold">{totalAvgExpense.toLocaleString()} ₮</div>
                <Separator className="my-4"/> 
                <div className="flex flex-col gap-4 text-xs">
                    {avgTxnAmountsOfTxnLabels.map(({ label, avgTxnAmount }, idx) => 
                        <div key={`eg-${idx}`} className="flex justify-between items-center">
                            <Badge variant={'outline'} >{TXN_LABELS[label as keyof typeof TXN_LABELS]}</Badge>
                            <div className="font-medium">{avgTxnAmount.toLocaleString()} ₮</div>
                        </div>
                    )}
                </div>
            </CardContent>
        </Card>
    )
}
