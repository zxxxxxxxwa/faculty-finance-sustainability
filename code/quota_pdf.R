# Independent arithmetic and inference check in base R.
# This script reads the PDFs before it reads any Python result. Run from repository root.
options(stringsAsFactors=FALSE, digits=15)
args <- commandArgs(trailingOnly=TRUE)
raw <- args[1]
inputs <- args[2]
target <- 'build'
pdfread <- function(file, first, last) {
  system2('pdftotext', c('-q','-layout','-f',first,'-l',last,
       shQuote(file.path(raw,paste0(file,'.pdf'))),'-'),stdout=TRUE)
}
norm <- function(name) {
  x <- gsub('[^A-Z]', '', toupper(name))
  x <- sub('(COUNTY|JOINT)$', '', x)
  x <- sub('^STATE(WIDE)?TOTALS?$','STATE', x)
  x
}
readblock <- function(file,page,ncols,cols) {
  lines <- pdfread(file,page,page+2)
  vals <- list()
  for (ln in lines) {
    words <- strsplit(trimws(ln),'[[:space:]]+')[[1]]
    if (length(words)<=ncols) next
    digits <- tail(words,ncols)
    if (any(!grepl('^[/$0-9,.%<()-]+$',digits))) next
    label <- paste(head(words,-ncols),collapse=' ')
    if (!grepl('^[A-Za-z]',label)) next
    key <- norm(label)
    if (key %in% names(vals)) stop(paste('Duplicate in',file,key))
    clean <- gsub('[,$%<>]','',digits)
    clean <- sub('^\\((.*)\\)$','-\\1',clean)
    clean[clean=='-'] <- NA
    vals[[key]] <- as.numeric(clean)
  }
  df <- as.data.frame(do.call(rbind,vals))
  names(df) <- cols
  stopifnot(nrow(df) %in% c(73,74), "STATE" %in% rownames(df))
  df
}
cross <- function(tab,wanted) {
  rowKey <- rownames(tab)
  # Only first line of a wrapped name may share the numeric row. Require unique prefix.
  index <- vapply(wanted,function(k) {
    ok <- which(rowKey==k)
    if (!length(ok)) ok <- which(startsWith(rep(k,length(rowKey)),rowKey))
    stopifnot(length(ok)==1)
    ok
  }, integer(1))
  stopifnot(!anyDuplicated(index))
  out <- tab[index,,drop=FALSE]
  rownames(out) <- wanted
  out
}
fon <- readblock("fon_2022",1,6,c('a','b','c','d','e','f'))
alloc <- readblock('academic_2023_24',10,5,c('old','A','allocated','spent','pct'))
hires <- readblock('academic_2023_24',13,4,c('prior','H','exits','end'))
early <- readblock('academic_2022_23',24,7,c('T0','F0','s0','B0','p0','I0','u0'))
late <- readblock('academic_2024_25',19,7,c('T1','F1','s1','B1','p1','I1','u1'))
key <- setdiff(rownames(fon),c('CALBRIGHT','STATE'))
base <- cbind(fon[key,c('a','b')],cross(alloc,key)['A'],cross(hires,key)['H'],
               cross(early,key)[c('T0','F0')],cross(late,key)[c('T1','F1')])
stopifnot(nrow(base)==72,sum(is.na(base$H))==7)
d <- transform(base, G=10*(b-a)/a,X=1e6*H/A,S=100*F0/T0,
            total=T0/1e4,million=A/1e6,Y=100*(F1/T1-F0/T0))
p <- d[complete.cases(d),]
cutPoint <- median(p$G)
lo <- p$X[p$G<=cutPoint]
hi <- p$X[p$G>cutPoint]
band <- c(max(min(lo),min(hi)),min(max(lo),max(hi)))
o <- subset(p,X>=band[1] & X<=band[2])
roster <- pdfread('transition_roster',97,97)
header <- grep('2024-25 P2',roster)
pos <- as.vector(gregexpr('20[0-9]+-[0-9]+ [PR][0-9]',roster[header])[[1]])
panel <- roster[(header+1):length(roster)]
tr <- c(trimws(substr(panel,pos[1],pos[2]-1)),trimws(substr(panel,pos[2],pos[3]-1)))
tr <- norm(tr[tr!='' & tr!='Joint'])
sw <- o[!rownames(o)%in%tr,]
stopifnot(length(tr)==15,all(tr %in% key),nrow(o)==60,nrow(sw)==47)
delta <- (alloc['STATE','A']/1e6)*(early['STATE','F0']/fon['STATE','b'])/early['STATE','T0']*100
summ <- function(b,se,df) {
  c(beta=unname(b), se=se, df=df, p=2*pt(-abs(b/se),df), lo95=b-qt(.975,df)*se,
    hi95=b+qt(.975,df)*se,lo90=b-qt(.95,df)*se,hi90=b+qt(.95,df)*se,
    p_tost=max(pt((b-delta)/se,df),pt((-b-delta)/se,df)))
}
calc <- function(u,method='HC3') {
  # Base R lm.fit and sandwich constructed directly after FWL partialling-out.
  X <- cbind(1,u$X,u$G,u$S,u$total,u$million)
  interaction <- u$X*u$G
  z <- lm.fit(X,interaction)$residuals
  b <- unname(sum(z*u$Y)/sum(z*z))
  fit <- lm.fit(cbind(X,interaction),u$Y)
  stopifnot(abs(unname(tail(fit$coefficients,1))-b)<1e-8)
  Q <- qr.Q(fit$qr)
  h <- rowSums(Q^2)
  w <- z/sum(z*z)
  if (method=='HC3') {
     se <- sqrt(sum((fit$residuals*w/(1-h))^2))
     df <- fit$df.residual
  } else {
     se <- sqrt(sum((fit$residuals*w)^2/(1-h)))
     M <- diag(length(h))-tcrossprod(Q)
     L <- M %*% diag(w/sqrt(1-h))
     eigenvalues <- eigen(crossprod(L),symmetric=TRUE,only.values=TRUE)$values
     df <- sum(eigenvalues)^2 / sum(eigenvalues^2)
  }
  c(n=nrow(u),summ(b,se,df))
}
check <- rbind(O=calc(o),ST=calc(sw),HC2_BM=calc(o,'HC2_BM'))
R_single <- t(vapply(1:nrow(o),function(i) calc(o[-i,]),numeric(ncol(check))))
colnames(R_single) <- colnames(check)
close <- function(a,b,tol=5e-9) {
  if (any(is.na(a)!=is.na(b)) || any(abs(a-b)>tol,na.rm=TRUE)) stop('Independent verification mismatch')
  max(abs(a-b),na.rm=TRUE)
}
published <- read.csv(file.path(inputs,"districts.csv"),colClasses=c(code="character"))
metrics <- read.csv("build/metrics.csv",colClasses=c(code="character"))
stopifnot(identical(metrics$code,published$code))
published <- cbind(published,metrics[c("X","G","Y","overlap2")])
idx <- match(rownames(d),norm(published$district))
stopifnot(!anyNA(idx),!anyDuplicated(idx))
primary_fields <- c('a','b','A','H','T0','F0','T1','F1','X','G','Y')
py_fields <- c('a22','b22','A23','H23','T22','F22','T24','F24','X','G','Y')
ref <- published[idx,py_fields]
err_source <- close(as.matrix(d[,primary_fields]),as.matrix(ref))
stopifnot(identical(rownames(o),norm(published$district[as.logical(published$overlap2)])))
py <- subset(read.csv("build/estimates.csv",colClasses=c(omit="character")),id=="O" & parameter=="difference")
v <- colnames(check)
reference <- py[match(c("main","ST","BM"),py$setting),v]
err_model <- close(check,as.matrix(reference))
singles <- subset(py,setting=="delete1")
ord <- match(published$code[as.logical(published$overlap2)], singles$omit)
err_single <- close(R_single,as.matrix(singles[ord,v]))
err <- data.frame(component=c("raw_and_derived_fields","single_deletions"),
        cases=c(nrow(d),nrow(R_single)),max_abs_error=c(err_source,err_single))
write.csv(err,file.path(target,"pdf_checks.csv"),row.names=FALSE)
print(err)
out <- data.frame(id="O",setting=c("main","ST","BM"),weight=0,omit="",role="primary",
    n=check[,"n"],estimate=check[,"beta"],se=check[,"se"],df=check[,"df"],
    lo95=check[,"lo95"],hi95=check[,"hi95"],p=check[,"p_tost"])
write.csv(out,"build/r_pdf.csv",row.names=FALSE)
