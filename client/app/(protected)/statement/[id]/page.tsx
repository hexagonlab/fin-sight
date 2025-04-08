import { getStatementBankAccounts, getStatementFrequency, getStatementLabelSummary, getStatementStatement, getStatementTransactionDateRange } from "../actions/statement";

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

  const { data: statementData, error: statError } = await getStatementStatement(id);
  const { data: labelSummaryData, error } = await getStatementLabelSummary(id);
  const { data: txnDateRangeData, error: tranError } = await getStatementTransactionDateRange(id);
  const { data: bankAccountsData, error: accountError } = await getStatementBankAccounts(id);
  const { data: frequencyData, error: freqError } = await getStatementFrequency(id);

  const statement = (statError == null) ? statementData.statement as Statement : undefined;
  const txns = statement ? statement.transactions as Transaction[] : undefined;
  console.log(labelSummaryData)
  const expenses = (error == null) ? labelSummaryData.expenses as Expense[] : [];
  const incomes = (error == null) ? labelSummaryData.incomes as Income[] : [];
  const txnDateRange = tranError == null && txnDateRangeData?.transaction_date_range != null ? txnDateRangeData.transaction_date_range as TxnDateRange : {
    min_txn_date: 'NA',
    max_txn_date: 'NA'
  };
  const bankAccounts = accountError == null ? bankAccountsData.bank_accounts as BankAccount[] : [];
  const incomeFrequency = freqError == null ? frequencyData.income_frequency as IncomeFrequency[] : [];
  const expenseFrequency = freqError == null ? frequencyData.income_frequency as ExpenseFrequency[] : [];

  return (
    <div className="flex flex-col gap-6 items-center max-w-4xl mt-9">
      <div className="grid grid-cols-2 gap-[36px] w-full">
        <div className="col-span-2">
          <InfoCard
            businessType={statement ? statement.business_type : "NA"}
            txnDateRange={txnDateRange}
            bankAccounts={bankAccounts}
            files={statement?.files ?? []}
          />
        </div>
        <IncomeCard data={incomes} frequencyData={incomeFrequency} />
        <ExpenseCard data={expenses} frequencyData={expenseFrequency} />

      </div>
      <Overview incomes={incomes} expenses={expenses} />
      <Card className="rounded-3xl">
        <CardHeader></CardHeader>
        <CardContent className="max-w-4xl">
          <DataTable columns={txnsColumns} data={txns ?? []} />
        </CardContent>
      </Card>
    </div>
  );
}
