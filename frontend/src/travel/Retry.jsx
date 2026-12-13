import {useEffect,useState} from 'react';

export function Retry({at, onRetry, label, primary=false}) {
  const [elapsed,setElapsed]=useState(false);
  useEffect(()=>{
    setElapsed(false);
    if(!at)return;
    let timer;
    function check(){
      if(Date.now()>=at){setElapsed(true);return;}
      timer=setTimeout(check,Math.min(at-Date.now(),60_000));
    }
    check();
    return ()=>clearTimeout(timer);
  },[at]);
  return <button type="button" className={primary?'button primary':'text-button'} disabled={Boolean(at)&&!elapsed} onClick={onRetry}>{label}</button>;
}
