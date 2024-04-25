import { useEffect, useState } from 'react'

export default function useUploadFile() {
    const [files, setFiles] = useState<any[]>([])

    useEffect(() => {

        console.log(`files length: ${files.length}`)
    
      
    }, [files])
    
  return {
    files,
    setFiles
  }
}
