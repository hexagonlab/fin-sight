import { Icons } from "@/components/icons"
import {
    Card,
    CardContent,
    CardDescription,
    CardFooter,
    CardHeader,
    CardTitle,
} from "@/components/ui/card"
import { Expense, Income } from "../validations"

type ExpenseCardProps = {
    data: Income[]
}

const calculate = (data: Expense[]): {
    last: number,
    previous: number,
} => {
    let last = 0;
    let previous = 0;

    if (data.length >= 2) {
        last = data[data.length - 1].txn_amount;
        previous = data[data.length - 2].txn_amount;
    } else if (data.length === 1) {
        last = data[0].txn_amount;
        previous = 0;
    } else {
        last = 0;
        previous = 0;
    }
    return {
        last,
        previous,
    }
}

export default function ExpenseCard({ data }: ExpenseCardProps) {
    const { last } = calculate(data);

    return (
        <Card >
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium ">
                    Зарлага
                </CardTitle>
                <Icons.tugrik />
            </CardHeader>
            <CardContent >
                <div className="text-2xl font-bold">{last.toLocaleString()} ₮</div>
            </CardContent>
        </Card>
    )
}
