import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import { getStatement } from "../actions/statement";
import { toast } from "sonner";

import { txnsColumns } from "../_components/txn-data-table/txns-columns";
import ExpenseCard from "../_components/expense-card";
import IncomeCard from "../_components/income-card";
import { BankAccount, Expense, Income, Statement, Transaction, TxnDateRange } from "../validations";
import Overview from "../_components/overview";
import InfoCard from "../_components/info-card";
import { DataTable } from "../_components/txn-data-table/data-table";
import { Card, CardContent, CardHeader } from "@/components/ui/card";

export default async function ProtectedPage({ params: { id } }: { params: { id: number } }) {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  const { data, error } = await getStatement(id);

  if (error) {
    console.log(error)
    redirect('/404')
  }

  const statement = data.statement as Statement;
  const txns = statement.transactions as Transaction[];
  const expenses = data.expenses as Expense[];
  const incomes = data.incomes as Income[];
  const txnDateRange = data.transaction_date_range as TxnDateRange;
  const bankAccounts = data.bank_accounts as BankAccount[];

  return (
    <div className="animate-in flex-1 flex flex-col gap-8 w-full items-center mt-9">
      <div className="flex flex-col gap-6 items-center max-w-6xl">
        <div className="grid grid-cols-2 gap-[36px] w-full">
          <div className="col-span-2">
            <InfoCard 
              businessType={statement.business_type} 
              txnDateRange={txnDateRange}
              bankAccounts={bankAccounts}
              files={statement.files}
              />
          </div>
          <IncomeCard data={incomes} />
          <ExpenseCard data={expenses} />
          
        </div>
        <Overview incomes={incomes} expenses={expenses} />
        <Card className="rounded-3xl">
          <CardHeader></CardHeader>
          <CardContent>
            <DataTable columns={txnsColumns} data={txns} />
          </CardContent>
        </Card>
        
      </div>
    </div >
  );
}
