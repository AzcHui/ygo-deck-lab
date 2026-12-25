class Ydk {
    constructor(name, ydk) {
        this.name = name;
        this.ydk = ydk;
    }
}

class CardItem {
    constructor(code, count) {
        this.code = code;
        this.count = count;
    }
}

function v0Encode(cardItem) {
    return parseInt(cardItem.code).toString();
}

function v0Decode(cardItemStr, count) {
    return new CardItem(parseInt(cardItemStr), count);
}

function v1Encode(cardItem) {
    let countBit = fillBefore(cardItem.count.toString(2), 2);
    let codeBit = fillBefore(cardItem.code.toString(2), 27);
    return countBit + codeBit;
}

function v1Decode(cardItemStr) {
    let count = parseInt(cardItemStr.substr(0, 2), 2);
    let code = parseInt(cardItemStr.substr(2, 27), 2);
    return new CardItem(code, count);
}

function v1Code(mainCardItemList, extraCardItemList, sideCardItemList) {
    let s = "";
    let d = "";
    s += fillBefore(mainCardItemList.length.toString(2), 8);
    s += fillBefore(extraCardItemList.length.toString(2), 4);
    s += fillBefore(sideCardItemList.length.toString(2), 4);
    for (let item of mainCardItemList) {
        s += v1Encode(item);
    }
    for (let item of extraCardItemList) {
        s += v1Encode(item);
    }
    for (let item of sideCardItemList) {
        s += v1Encode(item);
    }
    if (s.length % 8 !== 0) {
        s = fillAfter(s, s.length + 8 - (s.length % 8));
    }
    for (let i = 0; i < s.length; i = i + 8) {
        d += String.fromCharCode(parseInt(s.substr(i, 8), 2));
    }
    d = window.btoa(d);
    d = d.replace(/\+/g, "-");
    d = d.replace(/\//g, "_");
    return d;
}