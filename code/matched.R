# Reconstruct the four extensions directly from matched input fields.
args <- commandArgs(trailingOnly=TRUE)
D <- read.csv(file.path(args[1],"districts.csv"),colClasses=c(code="character"))
code <- D$code
stopifnot(length(code)==72,!anyDuplicated(code))
D$sw <- D$sw24
D <- transform(D,X=1e6*H23/A23,G=10*(b22-a22)/a22,T0=T22/1e4,A=A23/1e6,
    S=100*F22/T22,Y=100*(F24/T24-F22/T22),Y1=100*(I24/T24-I22/T22),
    first=100*(F23/T23-F22/T22),S_half=50*(F22+I22)/T22,half=50*((F23+I23)/T23-(F22+I22)/T22))
D$hi <- D$G>median(D$G[!is.na(D$X)])
ranges <- sapply(split(D$X,D$hi),range,na.rm=TRUE)
O <- D$X>=max(ranges[1,]) & D$X<=min(ranges[2,]) & !is.na(D$X)
ST <- O & D$sw==0
stopifnot(sum(O)==60,sum(ST)==47,all(D$A23==D$A24))
loc <- tapply(D$G[O],D$hi[O],median)
margin <- 100*150*(sum(D$F22)/18706.2)/sum(D$T22)
fit <- function(data,formula,par,H0=0,kind="HC3",equiv=FALSE){
    m <- lm(formula,data,na.action=na.fail)
    X <- model.matrix(m)
    n <- nrow(X)
    w <- rep(0,ncol(X))
    names(w) <- colnames(X)
    stopifnot(all(names(par)%in%names(w)))
    w[names(par)] <- par
    A <- solve(crossprod(X),t(X))
    lin <- drop(w%*%A)
    est <- sum(coef(m)*w)
    lever <- hatvalues(m)
    df <- df.residual(m)
    if(kind=="BM"){
        W <- diag(lin/sqrt(1-lever))
        v <- W%*%(diag(n)-X%*%A)%*%W
        df <- sum(diag(v))^2/sum(v^2)
        se <- sqrt(sum((lin*residuals(m))^2/(1-lever)))
    }else{
        se <- sqrt(sum((lin*residuals(m)/(1-lever))^2))
    }
    p <- if(equiv)max(pt((est-margin)/se,df),pt((-margin-est)/se,df)) else 2*pt(-abs(est-H0)/se,df)
    c(n=n,estimate=est,se=se,df=df,lo95=est-qt(.975,df)*se,hi95=est+qt(.975,df)*se,p=p)
}
paired <- function(x){
    t <- t.test(x)
    c(n=sum(is.finite(x)),estimate=unname(t$estimate),se=t$stderr,df=unname(t$parameter),lo95=t$conf.int[1],
       hi95=t$conf.int[2],p=t$p.value)
}
R <- list()
add <- function(id,tag,v,weight=NA_real_,omit="",role="primary"){
    row <- data.frame(id=id,setting=tag,weight=weight,omit=omit,role=role,as.list(v),check.names=FALSE)
    R[[length(R)+1]] <<- row
}
common_model <- function(g,j,kind="HC3",par=c("X:G"=diff(unname(loc)))){
    g$measure <- (1-j)*g$Y+j*g$Y1
    fit(g,measure~X*G+S+T0+A,par,kind=kind,equiv=!("X"%in%names(par)))
}
for(j in 0:1){
    for(v in list(c("main","HC3"),c("ST","HC3"),c("BM","BM"))){
        d <- D[if(v[1]=="ST")ST else O,]
        add("D1c",v[1],common_model(d,j,v[2]),j)
    }
    for(i in code[O])add("D1c","delete1",common_model(D[O & code!=i,],j),j,i)
    for(pt in 1:2)add("D1c",c("low","high")[pt],
          common_model(D[O,],j,par=c(X=1,"X:G"=loc[[pt]])),j,role="simple")
}
logchange <- function(a,b) 100*(log(a)-log(b))
for(tag in c("main","ST","all","inclusive")){
    d <- D[if(tag=="all")rep(TRUE,72) else if(tag=="ST")ST else O,]
    px <- if(tag=="inclusive")"K" else "Q"
    py <- if(tag=="inclusive")"I" else "F"
    c0 <- d[[paste0(px,22)]]/d$N22
    c1 <- d[[paste0(px,24)]]/d$N24
    s0 <- d[[paste0(py,22)]]/d$T22
    s1 <- d[[paste0(py,24)]]/d$T24
    cov <- logchange(c1,c0)
    load <- logchange(s1/c1,s0/c0)
    add("D2a",tag,paired(cov))
    add("D2b",tag,paired(cov-load))
    if(tag=="main"){
        a <- 50*(c1-c0)*(s0/c0+s1/c1)
        b <- 50*(c1+c0)*(s1/c1-s0/c0)
        stopifnot(max(abs(100*(s1-s0)-a-b))<1e-11)
        for(k in c("a","b"))add("D2b",k,paired(get(k)),role="percent")
    }
}
for (y in 23:24) {
    a <- D[[paste0("act1000_",y)]]
    D[[paste0("ok",y)]] <- abs(D[[paste0("s1000_",y)]]-a)<=.001*a
}
nz <- function(x)ifelse(is.na(x),0,x)
D <- transform(D,x=H_end24-H_end23,l=head24-head23,valid=H_end24<=head24 & H_end23<=head23,
   fiscal_local=(act8800_24-act8800_23)/1e6,fiscal_state=(act8600_24-act8600_23)/1e6,
   net_sep=sep_total24-nz(sep_total23),cost=s1100_24/step6_24-s1100_23/step6_23,
   start=s1100_24/step1_24-s1100_23/step1_23,run=10*log(actual24/actual23),
   same=used23-used22==A23 & used24-used23==A24 & A_total23>=used23 & A_total24>=used24,
   prior=logchange(actual22,actual21),curr=10*log(actual23/actual22))
D <- transform(D,clean=H_prior24==nz(H_prior23)+nz(H23) & H24-x==net_sep & net_sep>=0 & net_sep<=left24 &
   H_end23==nz(H_prior23)+nz(H23)-nz(sep_total23) & H_end24==H_prior24+H24-sep_total24)
stock <- subset(D,valid)
pc <- function(d,f)fit(d,f,c(x=1),H0=1)
add("D3b","main",pc(stock,l~x))
add("D3b","clean",pc(subset(stock,clean),l~x))
add("D3b","fiscal",pc(stock,l~x+head22+fiscal_local+fiscal_state+run))
add("D3b","same_use",pc(subset(stock,same),l~x))
add("D3d","main",pc(stock,cost~x))
add("D3d","start",pc(stock,start~x))
add("D3d","reconciled",pc(subset(stock,ok23 & ok24 & s1100_23>0 & s1100_24>0),cost~x))
add("D3d","same_use",pc(subset(stock,same),cost~x))
L <- D[O,]
Q <- quantile(L$prior,c(.25,.75),names=FALSE)
L$zu <- (L$prior-Q[1])/diff(Q)
prior <- function(d,f=first~X*G+S+T0+A+X*zu,params=c("X:zu"=1))
    fit(d,f,params,equiv=!("X"%in%names(params)))
add("D4l","main",prior(L))
add("D4l","demand",prior(L,first~X*G+S+T0+A+X*zu+curr))
add("D4l","half",prior(L,half~X*G+S_half+T0+A+X*zu))
for(i in code[O])add("D4l","delete1",prior(L[L$code!=i,]),omit=i)
for(j in 0:1)add("D4l",c("low","high")[j+1],prior(L,params=c(X=1,"X:zu"=j)),role="simple")
write.csv(do.call(rbind,R),"build/r_matched.csv",row.names=FALSE,na="")
