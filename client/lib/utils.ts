import { LabelSummary } from "@/app/(protected)/statement/validations";
import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export const calculateAvgTxnAmount = (txns: LabelSummary[]): number => {
  if (txns.length === 0) return 0;
  const sum = txns.reduce((acc, income) => acc + income.txn_amount, 0);
  const avg = sum / txns.length || 0;   

  return avg;
}

export const tugrikFormatter = (num: number): string => {
  return new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(num) + ' ₮'
}