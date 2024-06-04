import Link from "next/link";
import { Card, CardContent, CardFooter, CardHeader } from "./ui/card";
import { Button } from "./ui/button";
import { Icons } from "./icons";
import { auth, signOut } from "@/auth";
import { Badge } from "./ui/badge";

export default async function AuthButton() {
  const session = await auth()  
  const signOutAction = async () => {
    "use server";
    await signOut({
      redirectTo: '/login'
    })
  }
  
  if (!session) {
    return <Link
    href="/login"
    className="py-2 px-3 flex rounded-md no-underline"
  >
    Нэвтрэх
  </Link>
  }

  const { user } = session
  
  return <Card className="rounded-3xl max-h-64">
  <CardHeader className="flex flex-row items-start gap-8">
      <div className="flex flex-col gap-2">
        <h2 className="text-3xl font-medium">сайн уу!</h2>
        <p className="text-sm font-bold">{user?.name}</p>
        <p className="text-sm font-light">{user?.email}</p>
        {/* <div className="flex flex-col items-start gap-2">
          {user.group_membership.map(group => <Badge variant={'outline'} key={group}>{group.replace('/', '')}</Badge>)}
        </div> */}
        
      </div>
    
      <form action={signOutAction}>
        <Button type="submit" variant={'outline'} size={'icon'} className="bg-foreground rounded-full group cursor-pointe hover:bg-brand">
          {<Icons.logout className="h-6 w-6 fill-background"/>}
        </Button>
      </form>
  </CardHeader>
  <CardContent>
    <div className="h-12"></div>
  </CardContent>
  <CardFooter>
    <p className=" text-[10px]">
        Powered by © {" "}
        <a
            href="https://gopay.mn/"
            target="_blank"
            className="font-semibold hover:underline text-brand"
            rel="noreferrer"
        >
             Sainscore 
        </a>
        {" "}2024
    </p>
  </CardFooter>
</Card>
}
