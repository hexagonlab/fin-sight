import localFont from 'next/font/local'

const firsNeue = localFont({ src: './TTFirsNeue-Md.woff2', variable: '--font-firs-neue', display: 'swap', weight: '500', style: 'normal' })
const firsText = localFont({ src: './TTFirsText-Nm.woff2', variable: '--font-firs-text', display: 'swap', weight: '450', style: 'normal' })

export { firsNeue, firsText }