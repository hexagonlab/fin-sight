export default function Component() {
  return (
    <div className="flex-1 flex flex-col w-full px-8 justify-center gap-2 bg-gray-100 dark:bg-gray-900">
      <div className="space-y-4 text-center">
        <WrenchIcon className="mx-auto h-12 w-12 text-gray-500 dark:text-gray-400" />
        <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-50">Сайтын засвар үйлчилгээ</h2>
        <p className="text-gray-500 dark:text-gray-400">
          {`Бид одоогоор хуваарьт засвар үйлчилгээ хийж байна. Сайтыг удахгүй сэргээж, ажиллуулах болно.`}
        </p>
      </div>
    </div>
  )
}

function WrenchIcon(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg
      {...props}
      xmlns="http://www.w3.org/2000/svg"
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
    </svg>
  )
}