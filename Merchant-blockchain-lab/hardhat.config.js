module.exports = {
  solidity: {
    version: "0.8.28",
    settings: {
      evmVersion: "cancun",   // <-- tambahkan baris ini
      modelChecker: {solvers: ["eld"],
        engine: "chc",
        targets: [
          "assert",
          "underflow",
          "overflow",
          "divByZero",
          "outOfBounds"
        ],
        timeout: 20000
      }
    }
  }
};