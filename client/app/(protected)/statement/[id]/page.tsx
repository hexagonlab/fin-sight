import { getStatement } from "../actions/statement";

import { txnsColumns } from "../_components/txn-data-table/txns-columns";
import ExpenseCard from "../_components/expense-card";
import IncomeCard from "../_components/income-card";
import { BankAccount, Expense, ExpenseFrequency, Income, IncomeFrequency, Statement, Transaction, TxnDateRange } from "../validations";
import Overview from "../_components/overview";
import InfoCard from "../_components/info-card";
import { DataTable } from "../_components/txn-data-table/data-table";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { redirect } from "next/navigation";
import { createClient } from "@/utils/supabase/server";

export default async function ProtectedPage({ params: { id } }: { params: { id: number } }) {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  const { data: statementData, error: statError } = await getStatement(id, 'statement');
  const { data: labelSummaryData, error } = await getStatement(id, 'label_summary');
  const { data: txnDateRangeData, error: tranError } = await getStatement(id, 'transaction_date_range');
  const { data: bankAccountsData, error: accountError } = await getStatement(id, 'bank_accounts');
  const { data: frequencyData, error: freqError } = await getStatement(id, 'frequency');

  const statement = statementData.statement as Statement;
  const txns = statement.transactions as Transaction[];
  const expenses = labelSummaryData.expenses as Expense[];
  const incomes = labelSummaryData.incomes as Income[];
  const txnDateRange = txnDateRangeData.transaction_date_range as TxnDateRange;
  const bankAccounts = bankAccountsData.bank_accounts as BankAccount[];
  const incomeFrequency = frequencyData.income_frequency as IncomeFrequency[];
  const expenseFrequency = frequencyData.income_frequency as ExpenseFrequency[];

  return (
    <div className="flex flex-col gap-6 items-center max-w-4xl mt-9">
      <div className="grid grid-cols-2 gap-[36px] w-full">
        <div className="col-span-2">
          <InfoCard
            businessType={statement.business_type}
            txnDateRange={txnDateRange}
            bankAccounts={bankAccounts}
            files={statement.files}
          />
        </div>
        <IncomeCard data={incomes} frequencyData={incomeFrequency} />
        <ExpenseCard data={expenses} frequencyData={expenseFrequency} />

      </div>
      <Overview incomes={incomes} expenses={expenses} />
      <Card className="rounded-3xl">
        <CardHeader></CardHeader>
        <CardContent className="max-w-4xl">
          <DataTable columns={txnsColumns} data={txns} />
        </CardContent>
      </Card>
    </div>
  );
}
